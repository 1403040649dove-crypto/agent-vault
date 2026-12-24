"""v1.0.0. Run in isolated Blender background only. Leave the source file untouched."""
import bpy,bmesh,sys,runpy,json,math,importlib
from pathlib import Path

def need(ok,why):
    if not ok:raise ValueError(why)
def write(name,data):
    with (out/name).open('x',encoding='utf8') as f:json.dump(data,f,indent=2,allow_nan=False)
def activate(ob):
    bpy.ops.object.select_all(action='DESELECT')
    ob.hide_set(False); ob.hide_select=False
    ob.select_set(True)
    ctx.view_layer.objects.active=ob
def unwrap(ob):
    activate(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    need(bpy.ops.uv.unwrap(method='CONFORMAL',margin=.018)=={'FINISHED'},'UV unwrap failed')
    bpy.ops.object.mode_set(mode='OBJECT')
    ctx.view_layer.update()
def run():
    need(bpy.app.background,'background only')
    src=ctx.scene.objects.get(name)
    need(src and src.type=='MESH' and not src.modifiers and not src.data.shape_keys,'use a baked single closed mesh with marked seams')
    need(ctx.mode=='OBJECT' and src.matrix_world.to_3x3().determinant()>0,'apply transforms, use object mode')
    need(all(abs(x-1)<1e-4 for x in src.matrix_world.to_scale()),'apply scale before patterning')
    mesh=src.data
    bm=bmesh.new();bm.from_mesh(mesh)
    need(all(e.is_manifold and e.is_contiguous for e in bm.edges),'open, inverted or non-manifold edges')
    need(bm.calc_volume(signed=True)>1e-15 and all(f.calc_area()>0 for f in bm.faces),'check normals and degenerate faces')
    bm.free()
    mm=ctx.scene.unit_settings.scale_length*1000
    xyz=[list((src.matrix_world@v.co)*mm) for v in mesh.vertices]
    dims=[round(max(a)-min(a),4) for a in zip(*xyz)]
    need(abs(max(dims)-float(size))<.11,f'wrong size: {dims} mm, expected {size}')
    marked=sorted([sorted(e.vertices[:]) for e in mesh.edges if e.use_seam])
    need(marked,'no marked seams')
    mesh.calc_loop_triangles()
    with (out/'model.obj').open('x',encoding='ascii',newline='\n') as dst:
        for x,y,z in xyz:dst.write(f'v {x:.7f} {y:.7f} {z:.7f}\n')
        for tri in mesh.loop_triangles:dst.write('f '+' '.join(str(i+1) for i in tri.vertices)+'\n')
    write('seams.json',dict(format='openplush-seam-set',version=1,vertexIndexBase=0,seams=[dict(edge=e,kind='cut') for e in marked]))
    unwrap(src)
    auditor=runpy.run_path(str(audit),run_name='mesh_auditor')
    auditor['main'](['--object',src.name,'--out',str(out/'mesh-audit.json')])
    results=json.loads((out/'mesh-audit.json').read_text())
    row=results['objects'][0]
    need(row.get('uv_summary') and results['status']!='fail','mesh audit failed, check mesh-audit.json')
    # Keep the exact same topology for both plugin and OpenPlush.
    sys.path.insert(0,str(addons))
    plug=importlib.import_module('seams_to_plush_simulation')
    if not hasattr(bpy.types.Scene,'seams_to_plush_settings'):plug.register()
    # The plugin uses fixed tolerances. Scale only an expendable simulation copy.
    sim=src.copy();sim.data=src.data.copy()
    ctx.scene.collection.objects.link(sim)
    factor=5.0/max(src.dimensions)
    for vertex in sim.data.vertices:vertex.co*=factor
    sim.data.update();ctx.view_layer.update()
    activate(sim)
    res=bpy.ops.object.seams_to_plush(do_unwrap='CONFORMAL',keep_original=True,apply_modifiers=False,use_remesh=False)
    flat=ctx.active_object
    need(res=={'FINISHED'} and flat not in (src,sim) and flat.data!=mesh,'expected a separate unfolded duplicate')
    bm=bmesh.new();bm.from_mesh(flat.data)
    wires=sum(e.is_wire for e in bm.edges)
    n=len(bm.faces)
    bm.free()
    print('Faces',n,len(mesh.polygons),'Loose',wires,'scale',flat.get('S2S_UVtoWORLDscale',0),flush=True)
    need(n==len(mesh.polygons) and flat.data.uv_layers.active and wires>0 and flat.get('S2S_UVtoWORLDscale',0)>0,'plugin lost faces/UV/seams')
    res=bpy.ops.object.quick_clothsim(use_sewing=True,use_gravity=False,pressure_style='MEDIUM')
    need(res=={'FINISHED'} and any(m.type=='CLOTH' and m.settings.use_sewing_springs for m in flat.modifiers),'cloth simulation not enabled')
    ctx.scene.frame_set(1)
    ev=flat.evaluated_get(ctx.evaluated_depsgraph_get())
    start=[v.co.copy() for v in ev.data.vertices]
    for frame in (2,3):ctx.scene.frame_set(frame)
    now=flat.evaluated_get(ctx.evaluated_depsgraph_get()).data
    move=max((v.co-c).length for v,c in zip(now.vertices,start))
    need(math.isfinite(move) and move>0,'simulation did not advance')
    write('mesh-info.json',{'blender':bpy.app.version_string,'source_mm':dims,'vertices':len(xyz),'seam_edges':len(marked),'panels':row['uv_summary']['island_count'],'plugin_faces':n,'sewing_edges':wires,'simulation_only_scale':factor,'simulation_frames':3,'motion_scene_units':move})
if __name__=='__main__':
    name,out,addons,audit,size=sys.argv[sys.argv.index('--')+1:]
    out,addons,audit=map(Path,(out,addons,audit))
    ctx=bpy.context
    run()
