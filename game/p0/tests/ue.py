"""Run from an empty UE commandlet project with Python and Interchange enabled."""
import unreal as u
import os
tools = u.AssetToolsHelpers.get_asset_tools()
for name in ["pip","bend","vase"]:
    task = u.AssetImportTask()
    for key, value in dict(filename=os.path.join(os.environ["P0_GLB"],name+".glb"),
                           destination_path="/Game/P0Memory/"+name,replace_existing=True,
                           automated=True,save=False).items():
        task.set_editor_property(key,value)
    tools.import_asset_tasks([task])
    assets = [(a.get_class().get_name(),a.get_name()) for a in task.get_objects()]
    u.log("P0_IMPORT %s %s" % (name,assets))
    if not assets:
        u.log_error("P0_EMPTY "+name)
