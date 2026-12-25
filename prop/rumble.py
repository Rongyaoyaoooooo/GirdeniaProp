"""Install the same Android pad routing in both staged SDL trees."""
from pathlib import Path
from shutil import copyfile

def prepare(java):
    sdl = java/'org/libsdl/app'
    copyfile(Path(__file__).with_name('DdsRumble.java'), sdl/'DdsRumble.java')
    def patch(file, old, new):
        text = file.read_text(encoding='utf8')
        if text.count(old) != 1:
            raise ValueError(f'{file}: expected one {old!r}')
        file.write_text(text.replace(old, new), encoding='utf8')
    controller = sdl/'SDLControllerManager.java'
    patch(controller, 'boolean can_rumble = false;',
          'boolean can_rumble = DdsRumble.internal(joystickDevice);')
    call = 'mHapticHandler.rumble(device_id, low_frequency_intensity, high_frequency_intensity, length);'
    patch(controller, call, """if (DdsRumble.internal(InputDevice.getDevice(device_id))) {
            DdsRumble.play(low_frequency_intensity, high_frequency_intensity, length);
            return;
        }
        """ + call)
    game = java/'com/wither/nsmbw/GameActivity.java'
    for name, action in [('Resume', 'resume(this)'), ('Pause', 'pause()')]:
        signature = 'protected void on' + name + '() {'
        patch(game, signature, signature + '\n        org.libsdl.app.DdsRumble.' + action + ';')
