# Projekt działa w sesji Play In Editor. Nie modyfikuje innych projektów.
import sys, unreal
from pathlib import Path
p=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))/'Content'/'Python'
if str(p) not in sys.path:sys.path.insert(0,str(p))
import dk_start
if "-DziesiecinaLink" in unreal.SystemLibrary.get_command_line().split():
    sys.path.insert(0,str(p.parents[1]/'Polaczenie'))
    import live_ue
