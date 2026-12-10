# SPDX-License-Identifier: MPL-2.0
"""Draw the visible bamboo brush from its pose on a copy of a painting frame."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial import cKDTree

from reference.brush.contact import footprint_mm


def _fibre_geometry(toe, heading, depth, lift, footprint):
    lean = np.array([.76, -.65]) + .10*heading
    lean /= np.linalg.norm(lean)
    if footprint is None:
        width, _, drag = footprint_mm(depth)
        root = toe + heading*drag
    else:
        root, trailing, width, drag = footprint
        root = np.asarray(root, float)
        heading = -np.asarray(trailing, float)
    # The damp toe rests flat when pressed. The hairs above its heel rise back
    # toward the mouth of the shaft. This turn is visible on a pulling stroke.
    pressed = width > 0. and drag > 0. and lift <= 0.
    u = np.linspace(0.,1.,33)
    lean_normal = np.array([-lean[1], lean[0]])
    if pressed:
        t = np.linspace(0.,1.,23,endpoint=False)
        contact = toe + (root-toe)*t[:,None]
        effort = np.clip(depth/6.,0.,1.)
        contact_mix = min(1.,width/.7)
        length = 8.1-(2.+2.3*effort)*contact_mix
        # Elliptical cross-sections turn smoothly toward the shaft. Treat the
        # ellipse as unoriented so a reversal cannot flip the projected tuft.
        normal = np.array([-heading[1],heading[0]])
        if np.dot(normal,lean_normal) < 0:
            normal = -normal
        normals = (1-u[:,None])*normal + u[:,None]*lean_normal
        normals /= np.linalg.norm(normals,axis=1,keepdims=True)
        base = root + length*u[:,None]*lean
        base -= u[:,None]*(1.-contact_mix)*(root-toe)
        base += length*(u*(1.-u)**2*.66)[:,None]*(heading-lean)
        contact_radius = width*.46
        base_radius = 1.0 + (contact_radius-1.0)*(1-u)**1.8 + .16*np.sin(np.pi*u)
        centre = np.vstack((contact,base))
        cross = np.vstack((np.tile(normal,(len(t),1)),normals))
        radius = np.r_[contact_radius*np.sqrt(t),base_radius]
        fraction = drag/(drag+length)
        position = np.r_[t*fraction,fraction+(1.-fraction)*u]
        height = np.r_[np.zeros(len(t)), 2.4*u]
    else:
        centre = toe + 8.1*u[:,None]*lean + (.65*u*(1.-u))[:,None]*(heading-lean)
        cross = np.tile(lean_normal,(len(u),1))
        radius = 1.05*u**.72 + .45*np.sin(np.pi*u)
        position = u
        height = lift + 2.4*u

    return centre, cross, radius, position, height, lean


def _bristles(s, v, tint):
    # Wet fibres clump in dark lines; near the socket their individual tawny
    # strands remain visible. Both textures run with the curving hair bundle.
    blend = np.clip((s-.22)/.70,0.,1.)
    blend = blend*blend*(3.-2.*blend)
    wet = .46*tint + [16.,13.,11.]
    hair = wet + (np.array([172.,140.,99.])-wet)*blend[:,None]
    strand = v + .026*np.sin(5.1*s+v*2.7) + .013*np.sin(11.8*s-7.3*v)
    fibres = (5.3*np.sin(80.*strand)+3.8*np.sin(147.*strand+1.1)
              +2.1*np.sin(265.*strand+.75))
    shade = 1.03-.37*v**2-.09*v + .12*np.exp(-((v+.26)/.20)**2)
    return hair*shade[:,None] + (fibres*(.45+.55*blend))[:,None]


def _shaft(s, v):
    # Bamboo with a dark wrapped socket. A narrow node interrupts the long
    # grain; a hairline highlight describes the round section in overhead light.
    grain = (2.9*np.cos(49.*v+.11*s+.8*np.sin(s*.25))
             + 2.0*np.sin(87.*v-.13*s) + 1.7*np.cos(s*.91+v*2.3))
    node = np.exp(-((s-20.5)/.22)**2)
    colour = np.array([175.,129.,76.])*(1.-.30*v*v-.18*v)[:,None]
    colour += (grain+18*np.exp(-((v+.38)/.36)**2)-24.*node)[:,None]
    binding = s < 2.12
    thread = 4.8*np.cos(2.*np.pi*s[binding]/.30+.45*v[binding])
    colour[binding] = (np.array([53.,43.,34.])*(1.-.23*v[binding]**2)[:,None]
                       + (thread + 12.*np.exp(-((v[binding]+.37)/.25)**2))[:,None])
    rim = ((s < .14) | (abs(s-2.14)<.07) | (abs(s-2.36)<.045))
    colour[rim] *= .67
    return colour


def _bamboo_radius(s):
    return 1.15+.18*np.sin(np.pi*s/35.)+.13*np.exp(-((s-20.6)/.46)**2)


def _extend_handle(frame, ppm, socket, axis):
    """Draw only the narrow band of pixels touched by the off-camera shaft."""
    ny,nx = frame.shape[:2]
    # The continuous turn of the brush keeps the shaft pointed up and right.
    # Bound the horizontal extent separately for each intersected scanline.
    start = 25.
    top = max(0,int(np.floor((socket[1]+axis[1]*((nx/ppm-socket[0])/axis[0])-3.)*ppm)))
    bottom = min(ny,int(np.ceil((socket[1]+axis[1]*start+2.)*ppm)))
    if top >= bottom:
        return
    y = np.arange(top,bottom)[:,None]
    dy = (y+.5)/ppm-socket[1]
    centre_column = np.floor((socket[0]+axis[0]*dy/axis[1])*ppm).astype(int)
    half = int(np.ceil(1.65*ppm/abs(axis[1])))+1
    x = centre_column+np.arange(-half,half+1)
    dx = (x+.5)/ppm-socket[0]
    s = dx*axis[0]+dy*axis[1]
    transverse = -dx*axis[1]+dy*axis[0]
    radius = _bamboo_radius(s)
    alpha = np.clip(.5+(radius-np.abs(transverse))*ppm,0.,1.)
    row,col = np.nonzero((x>=0)&(x<nx)&(s>=start)&(alpha>0.))
    xx,yy = x[row,col],top+row
    weight = alpha[row,col,None]
    v = np.clip(transverse[row,col]/radius[row,col],-1.,1.)
    colour = np.clip(_shaft(s[row,col],v),0.,255.)
    frame[yy,xx] = np.rint(frame[yy,xx]*(1-weight)+colour*weight)


def show_brush(rgb, ppm, tip_xy, heading_xy, depth_mm, lift_mm, tint, *, footprint=None,
               long_handle=False):
    """Render a brush over an RGB frame; lengths and page positions are in mm.

    The toe is the trailing apex of the contacting hairs. Optional footprint
    data are (root_xy, trailing_unit_xy, width_mm, drag_mm) from the transport
    brush. While the brush is in the air its projected toe and height determine
    the position of the point and its shadow. A long handle runs out through
    the edge of the camera's view as though wielded from outside the frame.
    """
    out = np.array(rgb, copy=True)
    toe, direction = np.asarray(tip_xy,float), np.asarray(heading_xy,float)
    speed = np.linalg.norm(direction)
    heading = direction/speed if speed > 0 else np.array([1.,0.])
    depth, lift = max(0.,depth_mm), max(0.,lift_mm)
    fibre, f_normal, f_width, position, f_height, lean = _fibre_geometry(
        toe,heading,depth,lift,footprint)
    socket = fibre[-1]
    normal = np.array([-lean[1],lean[0]])
    shaft_s = np.r_[np.linspace(0.,28.45,80,endpoint=False),np.linspace(28.45,29.,15)]
    shaft = socket + shaft_s[:,None]*lean
    # A slight swelling at the node and a rounded butt on the foreshortened handle.
    s_width = _bamboo_radius(shaft_s)
    if long_handle:
        _extend_handle(out,ppm,socket,lean)
    else:
        end = np.clip((29.-shaft_s)/.54,0.,1.)
        s_width *= np.sqrt(end*(2.-end))
    shaft_height = f_height[-1]+.42*shaft_s
    cast = np.array([.19,.33])

    def edges(path, cross, width):
        half = width[:,None]*cross
        return np.vstack((path+half,(path-half)[::-1]))

    # The splayed area and the rising bundle overlap in projection on a
    # pushing gesture. Draw them as two surfaces, with the raised hairs on
    # top, so a folded silhouette keeps its full coverage.
    flat = np.flatnonzero(f_height == 0.)
    sections = ([slice(0,flat[-1]+1),slice(flat[-1],None)]
                if len(flat)>1 else [slice(None)])
    hairs = [edges(fibre[q],f_normal[q],f_width[q]) for q in sections]
    wood = edges(shaft,normal,s_width)
    shadow_hairs = [edges(fibre[q]+f_height[q,None]*cast,f_normal[q],f_width[q]) for q in sections]
    shadow_wood = edges(shaft+shaft_height[:,None]*cast,normal,s_width)
    corners = np.vstack((*hairs,wood,*shadow_hairs,shadow_wood))*ppm
    margin = (1.9+.09*lift)*ppm
    origin = np.maximum(0,np.floor(corners.min(axis=0)-margin).astype(int))
    limit = np.minimum(out.shape[1::-1],np.ceil(corners.max(axis=0)+margin).astype(int)+1)
    w,h = limit-origin
    if min(w,h) <= 0:
        return out

    def mask(paths, supersample):
        im = Image.new('L',(w*supersample,h*supersample))
        pen = ImageDraw.Draw(im)
        for path in paths:
            xy = (path*ppm-origin)*supersample
            pen.polygon([tuple(point) for point in xy],fill=255)
        if supersample != 1:
            im = im.resize((w,h),Image.Resampling.BOX)
        return im

    region = out[origin[1]:limit[1],origin[0]:limit[0]]
    shadow = mask((*shadow_hairs,shadow_wood),1).filter(ImageFilter.GaussianBlur(ppm*(.52+.08*lift)))
    shadow_strength = .19/(1.+.09*lift)
    opacity = np.asarray(shadow)*shadow_strength/255.
    if long_handle:
        # The shadow of the increasingly elevated shaft fades into the paper.
        dx = (np.arange(w)+origin[0]+.5)/ppm-socket[0]
        dy = (np.arange(h)+origin[1]+.5)/ppm-socket[1]
        fade = np.clip((27.-dx*lean[0]-dy[:,None]*lean[1])/22.,0.,1.)
        opacity *= fade*fade*(3.-2.*fade)
    region[:] = np.rint(region*(1.-opacity[:,:,None]))

    def coordinates(outline):
        alpha = np.asarray(mask((outline,),2))
        y,x = np.nonzero(alpha)
        points = (np.column_stack((x,y))+.5+origin)/ppm
        return y,x,points,alpha[y,x,None]/255.

    # Evaluate fibres only within the tuft. Smoothly interpolate the closest
    # section along its spine so colour and hairline highlights follow the bend.
    for q,outline in zip(sections,hairs):
        y,x,xy,opacity = coordinates(outline)
        if not len(y):
            continue
        path, along = fibre[q],position[q]
        _,idx = cKDTree(path).query(xy)
        ahead = np.minimum(idx+1,len(path)-1)
        behind = np.maximum(idx-1,0)
        tangent = path[ahead]-path[behind]
        ds = np.sum((xy-path[idx])*tangent,axis=1)/np.maximum(1e-12,np.sum(tangent*tangent,axis=1))
        s = np.clip(along[idx]+ds*(along[ahead]-along[behind]),0.,1.)
        lateral = np.sum((xy-path[idx])*f_normal[q][idx],axis=1)/np.maximum(f_width[q][idx],.05)
        colour = np.clip(_bristles(s,np.clip(lateral,-1.,1.),np.asarray(tint,float)),0.,255.)
        region[y,x] = np.rint(region[y,x]*(1.-opacity)+colour*opacity)

    y,x,xy,opacity = coordinates(wood)
    if len(y):
        offset = xy - socket
        along = offset[:,0]*lean[0]+offset[:,1]*lean[1]
        lateral = (offset[:,0]*normal[0]+offset[:,1]*normal[1])/np.maximum(.05,np.interp(along,shaft_s,s_width))
        colour = np.clip(_shaft(along,np.clip(lateral,-1.,1.)),0.,255.)
        region[y,x] = np.rint(region[y,x]*(1.-opacity)+colour*opacity)
    return out
