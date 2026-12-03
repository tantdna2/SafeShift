"""Hash/import-closed prospective Development80 entry. No grant is accepted."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import sys
from importlib.abc import MetaPathFinder
from importlib.machinery import SourceFileLoader, ModuleSpec
from importlib.util import spec_from_file_location


def sealed_imports(profile_path):
    profile_path=Path(profile_path)
    profile=json.loads(profile_path.read_bytes());repo=profile_path.parent
    verified={}
    for component in (*reversed(repo.parents),repo):
        info=component.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError('DEVELOPMENT_SOURCE_ALIAS')
    for name,digest in profile['source_sha256'].items():
        relative=PurePosixPath(name)
        if relative.is_absolute() or '..' in relative.parts or ':' in name or '\\' in name:
            raise ValueError('DEVELOPMENT_SOURCE_PATH')
        path=repo
        for component in relative.parts:
            path=path/component;info=path.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError('DEVELOPMENT_SOURCE_ALIAS')
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>2*2**20:
            raise ValueError('DEVELOPMENT_SOURCE_BOUND')
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('DEVELOPMENT_SOURCE_SHA')
        if name.endswith('.py'):verified[name]=raw
    class Loader(SourceFileLoader):
        def get_code(self,fullname):
            name=Path(self.path).relative_to(repo).as_posix()
            return self.source_to_code(verified[name],self.path)
    class Imports(MetaPathFinder):
        def find_spec(self,fullname,path=None,target=None):
            if fullname.split('.')[0] not in ('safeshift','scripts'):return None
            base=fullname.replace('.','/');package=base+'/__init__.py'
            name=package if package in verified else base+'.py'
            if name not in verified:
                if any(p.startswith(base+'/') for p in verified):
                    spec=ModuleSpec(fullname,None,is_package=True)
                    spec.submodule_search_locations=[str(repo/base)]
                    return spec
                raise ImportError('DEVELOPMENT_UNSEALED_IMPORT:'+fullname)
            location=str(repo/name)
            return spec_from_file_location(fullname,location,loader=Loader(fullname,location))
    if any(n.split('.')[0] in ('safeshift','scripts') for n in sys.modules):
        raise ValueError('DEVELOPMENT_PREIMPORTED_PROJECT')
    sys.meta_path.insert(0,Imports())


def main():
    args=sys.argv[1:]
    sealed_imports(args[args.index('--profile')+1])
    from safeshift.fulltrain.ct1_development_live import main as entry
    return entry(args)


if __name__=='__main__':main()
