import os
import shutil
import subprocess
import sys
import ctypes


def resource_dir():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def msg(title, text, error=False):
    try:
        ctypes.windll.user32.MessageBoxW(0, text, title, 0x40 if not error else 0x10)
    except Exception:
        print(text)


def main():
    try:
        src = resource_dir()
        appdir = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'CleaningCalculator')
        os.makedirs(appdir, exist_ok=True)

        files = ['CleaningCalculator.exe', 'Калькулятор_клининга_цены_и_коэффициенты.xlsx']
        for name in files:
            s = os.path.join(src, name)
            if os.path.exists(s):
                shutil.copy2(s, os.path.join(appdir, name))

        # Desktop shortcut
        ps = r"""
$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Калькулятор клининга.lnk');
$s.TargetPath=$env:LOCALAPPDATA+'\CleaningCalculator\CleaningCalculator.exe';
$s.WorkingDirectory=$env:LOCALAPPDATA+'\CleaningCalculator';
$s.Description='Калькулятор клининговых услуг';
$s.Save();
$sm=[Environment]::GetFolderPath('StartMenu')+'\Programs';
if(!(Test-Path $sm)){New-Item -ItemType Directory -Path $sm -Force|Out-Null};
$s2=(New-Object -ComObject WScript.Shell).CreateShortcut($sm+'\Калькулятор клининга.lnk');
$s2.TargetPath=$env:LOCALAPPDATA+'\CleaningCalculator\CleaningCalculator.exe';
$s2.WorkingDirectory=$env:LOCALAPPDATA+'\CleaningCalculator';
$s2.Description='Калькулятор клининговых услуг';
$s2.Save();
"""
        subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', ps], check=False, capture_output=True)

        msg('Установка завершена', f'Калькулятор клининга установлен в:\n{appdir}\n\nЯрлыки созданы на рабочем столе и в меню Пуск.')
    except Exception as e:
        msg('Ошибка установки', str(e), error=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
