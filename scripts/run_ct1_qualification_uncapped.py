"""V3 source-sealed Owner qualification entry; unapproved packet is blocked."""
import importlib.util
from pathlib import Path
import sys

def main():
    args=sys.argv[1:];bootstrap=Path(__file__).with_name('run_ct1_development.py')
    spec=importlib.util.spec_from_file_location('uncapped_qualification_bootstrap',bootstrap)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.sealed_imports(args[args.index('--profile')+1])
    from safeshift.fulltrain.ct1_qualification_uncapped import main as entry
    return entry(args)

if __name__=='__main__':main()
