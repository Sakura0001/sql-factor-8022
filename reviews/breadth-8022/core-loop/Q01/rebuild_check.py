"""Rebuild from original sources in a clean temporary output tree, compare raw inputs."""
import tempfile,subprocess,shutil,sys
from pathlib import Path
base=Path(__file__).resolve().parents[4]/'breadth-8022'
with tempfile.TemporaryDirectory() as name:
    temp=Path(name)/'breadth-8022'
    shutil.copytree(base/'tools',temp/'tools')
    (temp/'data').mkdir()
    shutil.copyfile(base/'data/q01.json',temp/'data/q01.json')
    shutil.copyfile(base/'sources.json',temp/'sources.json')
    for path in (base/'official',base.parent/'sprint8022',base.parent/'exports'):
        ((temp if path.parent==base else temp.parent)/path.name).symlink_to(path,target_is_directory=True)
    subprocess.run([sys.executable,'-B',str(temp/'tools/build.py')],check=True,timeout=60,stdout=subprocess.DEVNULL)
    for sub in ['data/catalog.jsonl','data/summary.json','data/sections.jsonl','local/manual.js','local/toc.js','local/help.js']:
        assert (temp/sub).read_bytes()==(base/sub).read_bytes(),sub
    result=temp/'local/catalog.js'
    if '--install' in sys.argv:
        shutil.copyfile(result,base/'local/catalog.js')
    assert result.read_bytes()==(base/'local/catalog.js').read_bytes()
print('PASS clean rebuild and raw data identity')
