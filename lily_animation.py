"""Procedural Stargazer lily. Requires numpy, moderngl, Pillow, ffmpeg and OpenGL 3.3
(EGL by default).
Run with --previews-only to inspect the four checkpoints before encoding.
"""
import argparse
import math
from pathlib import Path
import subprocess

import moderngl as gl
import numpy as np
from PIL import Image

W, H, FPS, SECONDS = 690, 766, 24, 9
GREEN = (.075, .29, .12)
RUST = (.45, .137, .047)
Z = np.array([0., 0., 1.])


def smooth(t, a, b):
    x = np.clip((t-a)/(b-a), 0, 1)
    return x*x*(3-2*x)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def bezier(u, points):
    u = np.asarray(u)[..., None]
    a, b, c, d = np.asarray(points)
    return (1-u)**3*a + 3*u*(1-u)**2*b + 3*u*u*(1-u)*c + u**3*d


def stem(u):
    return bezier(u, [(0,0,0), (.23,.06,1.6), (-.42,.12,3.2), (.16,0,4.65)])


def frame(axis):
    x = unit(np.cross(axis, Z if abs(axis[2]) < .94 else [0,1,0]))
    return x, np.cross(axis, x)


def grid(n, m):
    return np.meshgrid(np.linspace(0,1,n), np.linspace(-1,1,m), indexing='ij')


def tube(path, radii, sides=12):
    tangent = unit(np.gradient(path, axis=0))
    reference = np.eye(3)[np.argmin(np.abs(tangent[len(path)//2]))]
    a = unit(np.cross(tangent, reference))
    b = np.cross(tangent, a)
    angle = np.linspace(0,2*np.pi,sides+1)
    return path[:,None] + np.asarray(radii)[...,None,None]*(
        a[:,None]*np.cos(angle)[None,:,None]+b[:,None]*np.sin(angle)[None,:,None])


def ellipsoid(center, axis, length, width):
    u, v = grid(17, 20)
    a,b = frame(axis)
    return center + length*np.cos(np.pi*u)[...,None]*axis + (
        width*np.sin(np.pi*u)[...,None] *
        (np.cos(np.pi*v)[...,None]*a+np.sin(np.pi*v)[...,None]*b))


def tepal(u, v, base, axis, radial, side, size, opening, inner, variation):
    width = (.252 if inner else .203)*np.sin(np.pi*u)**.88*(.88+.22*u)
    reach = .09 + 1.25*u - .19*u**5
    height = .85*u*np.exp(-2.2*u) - .37*u**3 + .19*u**10
    height += .125*v*v*np.sin(np.pi*u) + .044*np.sin(19*u+variation+v)*v**4*u
    reach = (1-opening)*(.07+.24*np.sin(np.pi*u)) + opening*reach
    height = (1-opening)*(1.08*u+height*.17) + opening*height
    return base + size*(reach[...,None]*radial + height[...,None]*axis +
                        (width*v)[...,None]*side)


VERT = """
#version 330
uniform mat4 vp;
uniform int mode;
in vec3 pos; in vec3 normal; in vec3 color; in vec2 uv;
out vec3 p; out vec3 n; out vec3 c; out vec2 q;
void main(){p=pos;n=normal;c=color;q=uv;gl_Position=mode==8 ? vec4(pos.xy,.999,1.) : vp*vec4(pos,1);
gl_PointSize=clamp(uv.x,1.,mode==9 ? 38. : 5.);}
"""
FRAG = """
#version 330
uniform vec3 eye;
uniform int mode;
uniform float alpha;
uniform float mesh_growth;
in vec3 p; in vec3 n; in vec3 c; in vec2 q;
out vec4 frag;
float hash(vec2 x){return fract(sin(dot(x,vec2(127.1,311.7)))*43758.5453);}
void main(){
 if(mode==9){
   vec2 d=abs(gl_PointCoord-.5)*2.;
   float arms=pow(max(0.,1.-d.x-d.y),2.);
   float rays=exp(-min(d.x,d.y)*30.)*pow(max(0.,1.-max(d.x,d.y)),1.4);
   float halo=.19*exp(-10.*dot(d,d))*(1.-smoothstep(.70,1.,length(d)));
   frag=vec4(c,alpha*min(1.,arms+rays+halo));
   return;
 }
 if(mode==3 || mode==8){
   vec2 d=(gl_PointCoord-.5)*2.;
   if(mode==8)d.x*=1.25;
   float r=length(d);
   frag=vec4(c,alpha*max(0.,1.-r*r));
   return;
 }
 if(mode==2 || mode==6){frag=vec4(c,alpha);return;}
 vec3 N=normalize(n), V=normalize(eye-p);
 if(dot(N,V)<0.)N=-N;
 vec3 L=normalize(vec3(-2,3,5)-p);
 vec3 color=c;
 if(mode==5){
   vec2 cell=vec2(q.x*23.,q.y*6.);
   vec2 lattice=vec2(cell.x+.5*cell.y,cell.x-.5*cell.y);
   vec2 d=abs(fract(lattice+.5)-.5);
   float aa=clamp(length(fwidth(lattice))*.40,.025,.24);
   float dots=1.-smoothstep(.15-aa,.20+aa,length(d));
   float links=1.-smoothstep(.035,.095+aa,min(d.x,d.y));
   float edge=smoothstep(-.12,.87,q.y)*smoothstep(.25,.84,q.x);
   float zone=smoothstep(.10,.68,q.x)*(1.-smoothstep(.95,1.,q.x))*
       smoothstep(-.42,.37,q.y)*(1.-smoothstep(.96,1.,q.y));
   color=mix(color,vec3(.34,.54,.20),.65*edge);
   float net=max(.87*dots,links*.63*mesh_growth*smoothstep(.22,.76,edge));
   color=mix(color,vec3(.75,.81,.48),net*zone);
 }
 if(mode==1 || mode==4){
   float edge=abs(q.y);
   float grain=sin(q.y*95.+sin(q.x*18.)*.65)*.012;
   float pink=pow(max(0.,1.-edge*edge),2.4)*smoothstep(0.,.16,q.x)*
       (1.-.64*smoothstep(.39,.97,q.x));
   color=mix(vec3(1.,.929,.866),vec3(.92,.31,.51),pink);
   color=mix(color,vec3(.68,.12,.32),.55*exp(-abs(q.y)*15.)*sin(3.14159*q.x));
   color=mix(color,vec3(.73,.74,.34),.57*(1.-smoothstep(.015,.20,q.x)));
   vec2 tile=vec2(q.x*35.,q.y*10.);
   float dots=0.;
   for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
     vec2 id=floor(tile)+vec2(i,j);
     float h=hash(id);
     vec2 d=tile-id-vec2(hash(id+9.),hash(id+37.));
     float r=length(d*vec2(.83,1.12));
     float radius=.07+.13*h;
     dots=max(dots,(1.-smoothstep(radius-.035,radius+.055,r))*
       step(.33+q.x*.56+edge*.16,h));
   }
   color=mix(color+grain,vec3(.52,.055,.184),dots*.92*
     smoothstep(.10,.23,q.x)*(1.-smoothstep(.72,.94,q.x))*(1.-smoothstep(.71,.95,edge)));
   if(mode==4){
     float throat=(1.-smoothstep(.03,.44,q.x))*(1.-.65*edge);
     color=mix(vec3(.95,.952,.913)+grain,vec3(.70,.76,.48),.68*throat);
     color=mix(color,vec3(.70,.57,.33),dots*.27*smoothstep(.11,.23,q.x)*
          (1.-smoothstep(.45,.71,q.x)));
   }
 }
 float diff=max(dot(N,L),0.);
 float fill=max(dot(N,normalize(vec3(3.,-4.,3.))),0.);
 float spec=pow(max(dot(N,normalize(L+V)),0.),34.)*.12;
 float scatter=(mode==1 || mode==4) ? (.055+.095*pow(abs(q.y),4.))*max(-dot(N,L),0.) : 0.;
 frag=vec4(color*(.53+.40*diff+.14*fill)+spec+scatter*vec3(1.,.62,.74),alpha);
}
"""


class Renderer:
    def __init__(self, backend):
        self.ctx = gl.create_standalone_context(backend=backend)
        c = self.ctx
        self.program = c.program(vertex_shader=VERT, fragment_shader=FRAG)
        self.target = c.simple_framebuffer((W,H), samples=min(c.max_samples,4))
        self.resolved = c.simple_framebuffer((W,H))
        c.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self.topologies = {}
        rng = np.random.default_rng(17)
        self.dust = rng.uniform([-2,-1.25,-.4],[2,1.25,5.7],(245,3))
        self.travel = rng.uniform(0,6,(245,3))
        self.sizes = rng.uniform(1.3,3.6,245)
        self.snow_x = rng.uniform(-1.02,1.02,66)
        self.snow_offset = rng.uniform(0,2.24,len(self.snow_x))
        self.snow_speed = rng.uniform(.23,.47,len(self.snow_x))
        self.snow_size = rng.uniform(1.9,4.1,len(self.snow_x))
        self.snow_phase = rng.uniform(0,2*np.pi,len(self.snow_x))
        self.ring_jitter = rng.uniform(-.5,.5,(7,88,2))
        backdrop = np.zeros((H,W,3), dtype=np.uint8)
        y,x = np.ogrid[:H,:W]
        glow = np.exp(-((x-W/2)/(.55*W))**2-(y/(.24*H))**2)
        backdrop[:] = glow[...,None]*[4,8,22]
        self.backdrop = Image.fromarray(backdrop)

    def indices(self,n,m,wire):
        key = n,m,wire
        if key not in self.topologies:
            ids = np.arange(n*m,dtype='i4').reshape(n,m)
            a,b,c,d = ids[:-1,:-1],ids[1:,:-1],ids[:-1,1:],ids[1:,1:]
            if wire:
                index = np.concatenate([np.stack((ids[:-1],ids[1:]),-1).ravel(),
                                        np.stack((ids[:,:-1],ids[:,1:]),-1).ravel()])
            else:
                index = np.stack((a,b,c,c,b,d),-1).ravel()
            self.topologies[key] = self.ctx.buffer(index.tobytes())
        return self.topologies[key]

    def draw(self, p, color, uv=None, mode=0, alpha=1.):
        shape = p.shape[:-1]
        if p.ndim == 3:
            n = unit(np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1)))
            index = self.indices(*shape, mode==2)
        else:
            n = np.zeros_like(p)
            index = None
        if uv is None:
            uv = np.zeros((*shape,2))
        colors = np.broadcast_to(color,p.shape)
        vertices = np.concatenate((p,n,colors,uv),axis=-1).astype('f4')
        buffer = self.ctx.buffer(vertices.tobytes())
        vao = self.ctx.vertex_array(self.program,[(buffer,'3f 3f 3f 2f','pos','normal','color','uv')],index)
        self.program['mode'].value = mode
        self.program['alpha'].value = alpha
        primitive = {2: gl.LINES, 3: gl.POINTS, 8: gl.POINTS, 9: gl.POINTS, 6: gl.LINE_STRIP}.get(mode, gl.TRIANGLES)
        vao.render(primitive)
        vao.release()
        buffer.release()

    def camera(self,t):
        angle = .13 + 1.8*np.pi*(t-1)
        target = np.array([0,0,3.19])
        eye = target + np.array([7.7*np.sin(angle),-7.7*np.cos(angle),2.0])
        f = unit(target-eye)
        r = unit(np.cross(f,Z))
        up = np.cross(r,f)
        view = np.eye(4)
        view[:3,:3] = np.stack((r,up,-f))
        view[:3,3] = -view[:3,:3]@eye
        d = 1/math.tan(math.radians(28.5))
        proj = np.array([[d*H/W,0,0,0],[0,d,0,0],[0,0,-31/29,-60/29],[0,0,-1,0]])
        self.program['vp'].write((proj@view).T.astype('f4').tobytes())
        self.program['eye'].value = tuple(eye)

    def particles(self,t):
        wander = .13*np.sin(self.travel+t*np.array([7.,5.,4.]))
        p = self.dust+wander
        settle = smooth(t,.13,.33)
        p = p*(1-settle) + settle*stem(np.clip(self.dust[:,2]/5.8,0,1))
        c = self.ctx
        c.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        uv = np.column_stack((self.sizes,np.zeros(len(p))))
        if t < .45:
            self.draw(p,(.84,.89,1.),uv,3,.84*(1-smooth(t,.28,.45)))
        c.disable(gl.BLEND)

    def falling_snow(self,t):
        elapsed = SECONDS*t
        x = self.snow_x+.028*np.sin(self.snow_phase+1.7*elapsed)
        y = 1.12-(self.snow_offset+elapsed*self.snow_speed)%2.24
        flakes = np.column_stack((x,y,np.zeros(len(x))))
        brightness = .53+.37*np.sin(self.snow_phase+1.25*elapsed)**2
        color = np.repeat(brightness[:,None],3,axis=1)
        uv = np.column_stack((self.snow_size,np.zeros(len(x))))
        self.ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        self.draw(flakes,color,uv,8,.88*smooth(t,.17,.37))
        self.ctx.disable(gl.BLEND)

    def root_circle(self,t):
        reveal = smooth(t,.035,.18)
        if reveal <= 0:
            return

        def polar(radius,angle,height):
            return np.stack((radius*np.cos(angle),radius*np.sin(angle),
                             np.full_like(angle,height)),axis=-1)

        c = self.ctx
        c.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        pulse = .88+.10*np.cos(2*np.pi*1.75*t)
        radius = 1.54
        rotation = -.68*t
        theta = np.linspace(0,2*np.pi*reveal,320)+rotation
        c.line_width = 5.0
        self.draw(polar(radius,theta,-.06),(1.,1.,1.),mode=6,alpha=.12*pulse)
        c.line_width = 1.65
        self.draw(polar(radius,theta,-.045),(1.,1.,1.),mode=6,alpha=.93*pulse)
        c.line_width = 1.0

        inner = smooth(t,.055,.17)
        inner_theta = np.linspace(0,2*np.pi*inner,240)+rotation
        self.draw(polar(1.28,inner_theta,-.044),(1.,1.,1.),mode=6,alpha=.69*pulse)
        mark_alpha = .74*pulse*smooth(t,.10,.20)
        marks = np.arange(28)*2*np.pi/28+rotation
        ticks = np.stack((polar(1.36,marks,-.041),
                          polar(1.41+.035*(np.arange(28)%4==0),marks,-.041)),axis=1)
        self.draw(ticks.reshape(-1,3),(1.,1.,1.),mode=2,alpha=mark_alpha)
        corners = polar(np.array([1.50,1.43,1.36,1.43,1.50]),
                        marks[::4,None]+[0,.034,0,-.034,0],-.039)
        diamonds = np.stack((corners[:,:-1],corners[:,1:]),axis=2)
        self.draw(diamonds.reshape(-1,3),(1.,1.,1.),mode=2,alpha=mark_alpha)

        # The rows rise and flare outward like the wall of a shallow bowl.
        for row,jitter in enumerate(self.ring_jitter):
            count = 88-8*row
            layer = row/6
            progress = (np.arange(count)+.5*(row%2)+.63*jitter[:count,0])/count
            visible = progress <= reveal
            angle = rotation+2*np.pi*progress[visible]
            distance = radius+.035+.35*layer**1.25+.029*jitter[:count,1][visible]
            dots = polar(distance,angle,-.035+.47*layer)
            dots[:,2] += .027*layer*np.sin(angle*11+row)
            sizes = 3.4-1.52*layer+.32*jitter[:count,0][visible]
            uv = np.column_stack((sizes,np.zeros(len(dots))))
            alpha = .82*pulse*(1-.80*layer)**1.25
            if len(dots):
                self.draw(dots,(1.,1.,1.),uv,3,alpha)

        gather = smooth(t,.026,.15)
        spark_angles = self.snow_phase[:28]+rotation
        spark_radius = radius+(1-gather)*(.30+.46*np.sin(4*spark_angles)**2)
        sparks = polar(spark_radius,spark_angles,-.025)
        sparks[:,2] += (1-gather)*(.14+.47*np.cos(spark_angles)**2)
        spark_uv = np.column_stack((np.full(len(sparks),3.1),np.zeros(len(sparks))))
        self.draw(sparks,(1.,1.,1.),spark_uv,3,
                  .70*smooth(t,.026,.071)*(1-smooth(t,.12,.20)))
        c.disable(gl.BLEND)

    def vegetation(self,t):
        grow = smooth(t,.16,.39)
        if grow <= 0:
            return
        s = np.linspace(0,grow,57)
        self.draw(tube(stem(s),.039-.018*s+.0025*np.sin(26*s)),GREEN)
        u,v = grid(32,13)
        for i in range(9):
            at = .12+.084*i
            leaf = smooth(t,.28+i*.015,.41+i*.015)
            if grow < at or leaf <= 0:
                continue
            phi=i*2.399+2.5
            axis=np.array([np.cos(phi),np.sin(phi),0])
            side=np.cross(Z,axis)
            length=(1.17-.04*i+.16*np.sin(i*2.2))*leaf
            width=.154*np.sin(np.pi*u)**.83*leaf
            height=(.42*u-.78*u*u+.08*v*v*np.sin(np.pi*u))*leaf
            p=stem(at)+(u*length)[...,None]*axis+(v*width)[...,None]*side+height[...,None]*Z
            rib=np.exp(-abs(v)*13)
            veins=np.exp(-11*abs(np.sin(43*u-5*abs(v))))*(1-u)*abs(v)
            tint=(.79+.26*(1-abs(v))+.40*rib+.14*veins)
            self.draw(p,tint[...,None]*np.array([.102,.325,.115]),
                      np.stack((u,v),axis=-1),mode=5)

    def lace(self, path, radius, turns, gain, orient_to_path=False):
        """Draw two fine strands with alternating open loops and bead highlights."""
        if gain <= 0:
            return
        u = np.linspace(0,1,481)
        centers = path(u)
        if orient_to_path:
            normal = unit(np.gradient(centers,axis=0))
            a = unit(np.cross(normal,Z))
            b = unit(np.cross(normal,a))
        else:
            a,b = np.array([1,0,0]),np.array([0,1,0])
        theta = 2*np.pi*turns*u
        spread = radius*(.19+.10*np.sin(theta*2.7))
        swing = radius*(1+.16*np.sin(theta*.82))
        radial = np.cos(theta)[:,None]*a+np.sin(theta)[:,None]*b
        backbone = centers+swing[:,None]*radial
        self.ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        self.ctx.line_width = 2.1
        self.draw(backbone,(.91,.94,1.),mode=6,alpha=.74*gain)
        self.ctx.line_width = 1.0
        for sign in (-1,1):
            phase = theta+sign*(.25+.18*np.sin(9*theta))
            radial = np.cos(phase)[:,None]*a+np.sin(phase)[:,None]*b
            strand = centers+(swing+sign*spread*np.cos(8*theta))[:,None]*radial
            self.draw(strand,(.86,.91,1.),mode=6,alpha=.33*gain)
            k = np.arange(4 if sign < 0 else 0,len(u),9)
            drift = sign*.36*radius*(.36+np.sin(17*theta[k]))[:,None]
            beads = strand[k]+drift*radial[k]
            uv = np.column_stack((2.0+.7*np.cos(19*theta[k]),np.zeros(len(k))))
            self.draw(beads,(.97,.98,1.),uv,mode=3,alpha=.66*gain)
        self.ctx.disable(gl.BLEND)

    def stem_lace(self,t):
        extent = np.clip((t-.36)/.178,0,1)
        if extent <= 0:
            return
        gain = smooth(t,.36,.415)*(1-smooth(t,.56,.72))
        self.lace(lambda u: stem(.19+.81*extent*u),
                  .39, 4.8*extent, gain)

    def flower_sparks(self,t,arrival,center,index):
        age = (t-arrival)*SECONDS
        if not 0 <= age < .68:
            return
        self.ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        flash = (1-smooth(age,.035,.18))
        star_size = 15+20*smooth(age,0,.076)
        self.draw(center[None],(1.,1.,1.),np.array([[star_size,0.]]),9,.98*flash)

        angles = np.arange(11)*2.39996+index*1.11
        travel = .36+.30*np.sin(angles*3)**2
        elapsed = np.maximum(0,age-.04-.047*(np.arange(11)%4))
        xyz = center+np.column_stack((np.cos(angles)*travel*elapsed,
                                      np.sin(angles)*travel*elapsed,
                                      elapsed*(.23+.46*np.cos(angles)**2)-2.6*elapsed**2))
        shine = smooth(elapsed,0,.055)*(1-smooth(elapsed,.20,.53))
        sizes = 2.2+2.2*np.sin(angles)**2
        uv = np.column_stack((sizes,np.zeros(len(xyz))))
        self.draw(xyz,shine[:,None]*np.ones((1,3)),uv,3,.94)
        self.ctx.disable(gl.BLEND)

    def flowers(self,t):
        arrangements = [
            (.88,(-1.03,.00,.04),(-.65,-.65,.41),.89,'pink'),
            (.75,(.98,-.18,.08),(.62,-.66,.48),.84,'pink'),
            (1.,(.03,-.32,.39),(.04,-.95,.49),1.08,'pink'),
            (.91,(1.04,.32,.40),(.48,.17,.92),.65,'bud'),
            (.93,(-1.15,.64,.26),(-.54,-.29,.77),.73,'white'),
            (.79,(.03,.68,.14),(.09,.93,.50),.75,'white'),
            (.84,(1.30,.52,.26),(.64,.08,.58),.71,'white'),
            (1.,(-.82,.86,.98),(-.25,.91,.49),.78,'white'),
        ]
        wires = []
        for i,(at,offset,direction,size,kind) in enumerate(arrangements):
            departure = .36+.178*(at-.19)/.81
            arrival = departure+.046+(.021 if i == 7 else 0.)
            start = arrival+.031
            progress = smooth(t,departure,arrival)
            emerging = smooth(t,start,start+.093)
            if progress <= 0:
                continue
            root=stem(at)
            axis=unit(np.array(direction))
            offset=np.array(offset)
            base=root+offset
            controls = [root,root+.34*offset+.19*Z,root+.64*offset-.13*axis,base]
            gain = smooth(t,departure,departure+.012)*(1-smooth(t,start,start+.06))
            if gain > 0:
                self.lace(lambda u: bezier(u*progress, controls),
                          .081,1.1*progress,gain,orient_to_path=True)
            pedicel=bezier(np.linspace(0,progress,24),controls)
            self.draw(tube(pedicel,np.linspace(.023,.012,24)),GREEN)
            self.flower_sparks(t,arrival,base,i)
            if emerging <= 0:
                continue
            a,b=frame(axis)
            if kind == 'bud':
                u,v=grid(37,29)
                width=.202*np.sin(np.pi*u)**.78*(1.29-.72*u)
                seam=1+.055*np.cos(6*np.pi*v)
                direction=np.cos(np.pi*v)[...,None]*a+np.sin(np.pi*v)[...,None]*b
                p=base+emerging*((.90*u)[...,None]*axis+(width*seam)[...,None]*direction)
                colors=np.array([.24,.42,.16])+smooth(u,.24,.83)[...,None]*np.array([.62,.03,.34])
                colors*= (1-.14*np.cos(6*np.pi*v)**12)[...,None]
                self.draw(p,colors)
                continue
            opening=smooth(t,start+.01,start+.21)
            delay=(start-.53)*.75
            solid=smooth(t,.65+delay,.78+delay)
            light=smooth(t,.718+delay,.84+delay*.55)
            material=4 if kind == 'white' else 1
            wire_color=(.94,.78,.85) if kind == 'white' else (1.,.37,.62)
            for j in range(6):
                phi=j*np.pi/3+.29*i+.27
                radial=np.cos(phi)*a+np.sin(phi)*b
                side=np.cross(axis,radial)
                u,v=grid(49,23)
                p=tepal(u,v,base,axis,radial,side,size*emerging,opening,j%2,j+2*i)
                uv=np.stack((u,v),axis=-1)
                if solid > 0:
                    if solid < 1:
                        self.ctx.enable(gl.BLEND)
                    self.draw(p,(1,1,1),uv,material,solid)
                    self.ctx.disable(gl.BLEND)
                if solid < 1:
                    # Offset the open grid slightly above the solid face.
                    u,v=grid(20,10)
                    wire=tepal(u,v,base+.005*axis,axis,radial,side,size*emerging,opening,j%2,j+2*i)
                    wires.append((wire,wire_color,.79*emerging*(1-solid)))
                if light > 0:
                    s=np.linspace(0,1,24)
                    end=base+size*light*(.83*axis+.40*radial)
                    path=bezier(s,[base+.045*radial,base+size*light*(.42*axis+.06*radial),
                                  end-.19*size*light*axis,end])
                    self.draw(tube(path,.009*size*(1-.34*s)),(.69,.78,.42))
                    anther_axis=unit(.5*axis+.62*radial+.51*side)
                    self.draw(ellipsoid(end,anther_axis,.105*size*light,.032*size*light),RUST)
                    self.draw(ellipsoid(end+.022*size*side,anther_axis,.091*size*light,.014*size*light),
                              (.60,.232,.069))
            if light > 0:
                tip=base+size*light*(1.02*axis+.092*b)
                path=bezier(np.linspace(0,1,27),[base,base+.34*(tip-base),tip-.18*axis,tip])
                self.draw(tube(path,.016*size),(.62,.69,.28))
                for j in range(3):
                    phi=j*2*np.pi/3
                    lobe=np.cos(phi)*a+np.sin(phi)*b
                    self.draw(ellipsoid(tip+.023*size*lobe,lobe,.034*size,.022*size),(.57,.38,.30))
        self.ctx.enable(gl.BLEND)
        for p,color,alpha in wires:
            self.draw(p,color,mode=2,alpha=alpha)
        self.ctx.disable(gl.BLEND)

    def render(self,t):
        c=self.ctx
        self.target.use()
        self.target.clear(0,0,0,0)
        c.enable(gl.DEPTH_TEST)
        self.camera(t)
        self.program['mesh_growth'].value = smooth(t,.41,.69)
        self.root_circle(t)
        self.vegetation(t)
        self.stem_lace(t)
        self.flowers(t)
        self.particles(t)
        self.falling_snow(t)
        c.copy_framebuffer(self.resolved,self.target)
        # GL readback is bottom-first. Add glow only where coverage permits it.
        raw=np.frombuffer(self.resolved.read(components=4,alignment=1),dtype=np.uint8).reshape(H,W,4)[::-1]
        bg=np.asarray(self.backdrop)
        rgb=np.minimum(raw[:,:,:3].astype(np.uint16)+bg*(1-raw[:,:,3:4]/255),255).astype(np.uint8)
        return Image.fromarray(rgb)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('lily_growth.mp4'))
    parser.add_argument('--previews',type=Path,default=Path('lily_checkpoints'))
    parser.add_argument('--previews-only',action='store_true')
    parser.add_argument('--backend', default='egl')
    args=parser.parse_args()
    renderer=Renderer(args.backend)
    args.previews.mkdir(exist_ok=True,parents=True)
    for percent in (20,50,80,100):
        renderer.render(percent/100).save(args.previews/f'{percent:03}.png')
    if args.previews_only:
        return
    args.output.parent.mkdir(exist_ok=True,parents=True)
    temporary=args.output.with_suffix('.partial.mp4')
    command=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo',
             '-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),
             '-i','pipe:0','-an','-c:v','libx264','-threads','4','-crf','17',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(temporary)]
    try:
        with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
            for frame in range(SECONDS*FPS):
                image=renderer.render(frame/(SECONDS*FPS-1))
                encoder.stdin.write(image.tobytes())
                if (frame+1)%FPS==0:
                    print(f'Encoded {frame+1}/{SECONDS*FPS} frames',flush=True)
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('ffmpeg encoding failed')
        temporary.replace(args.output)
    finally:
        temporary.unlink(missing_ok=True)


if __name__=='__main__':
    main()
