"""Direct Interchange import in the same disposable commandlet project."""
import unreal as u
import os

manager = u.InterchangeManager.get_interchange_manager_scripted()
for asset in ("pip","bend","vase"):
    source = manager.create_source_data(os.path.join(os.environ["P0_GLB"],asset+".glb"))
    opts = u.ImportAssetParameters()
    opts.is_automated = True
    opts.replace_existing = True
    dest = "/Game/P0Direct/"+asset
    ok = manager.import_asset(dest,source,opts)
    data = u.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(dest,recursive=True)
    u.log("P0_DIRECT %s %s %s" % (asset, ok, [(str(x.asset_name),str(x.asset_class_path.asset_name)) for x in data]))
