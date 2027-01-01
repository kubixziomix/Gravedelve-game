import unreal as u
import traceback, time, gc, importlib
import dk_game
from pathlib import Path
from dk_game import ROOT

boot=time.monotonic()
game=None
failed=False
attempt=0
flags=u.SystemLibrary.get_command_line().split()
auto='-DKPlay' in flags
testing='-DKTest' in flags
file=ROOT/'Saved'/'Dziesiecina.txt'
def report(txt):
    u.log('DK_MSG '+txt)
    with file.open('a',encoding='utf-8') as fp:print(txt,file=fp)
def frame(dt):
    global game,failed,auto,attempt
    try:
        level=u.get_editor_subsystem(u.LevelEditorSubsystem)
        if not level:return
        if not level.is_in_play_in_editor():
            if game is not None:
                if not testing and not failed and game.s.file:game.s.save()
                game=None
                gc.collect()
                report('Koniec Play')
            failed=False;attempt=0
            if auto and time.monotonic()-boot>.4:
                ed=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
                if ed and ed.get_name()=='Wrzosowisko':
                    auto=False;level.editor_request_begin_play()
            return
        auto=False
        if failed:return
        if game is None:
            world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
            if not world or 'Wrzosowisko' not in world.get_name():return
            pc=u.GameplayStatics.get_player_controller(world,0)
            if not pc or not pc.get_controlled_pawn():return
            attempt+=1
            if attempt<2:return
            game=dk_game.Game(world,dk_game.load_art(),testing)
            report('Scena gotowa')
        game.tick(dt)
    except Exception:
        failed=True
        report(traceback.format_exc())
token=u.register_slate_post_tick_callback(frame)

