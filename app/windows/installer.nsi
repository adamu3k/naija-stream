; One-file installer. Build on Windows or Linux after "make.py --keep":  makensis app/windows/installer.nsi
Unicode true
!include LogicLib.nsh
Name "Naija Stream"
OutFile "..\..\Windows\Naija-Stream-Setup.exe"
Icon "icon.ico"
RequestExecutionLevel user      ; Windows asks for permission later, only if the plugin folder needs it
SetCompressor /SOLID lzma
InstallDir "$PROFILE\Streaming"
Caption "Naija Stream setup"
ShowInstDetails show
Page instfiles
Section
  SetOutPath "$PLUGINSDIR\p"
  DetailPrint "Unpacking"
  File /r "..\..\Windows\Naija-Stream-Windows\files"
  DetailPrint "Follow the steps in the black window"
  StrCpy $1 ""
  ${If} ${Silent}
    StrCpy $1 "--yes"
  ${Else}
    StrCpy $1 "--pause"
  ${EndIf}
  ExecWait '"$PLUGINSDIR\p\files\python\python.exe" -X utf8 "$PLUGINSDIR\p\files\app\win_setup.py" $1' $0
  SetOutPath "$TEMP"
  SetErrorLevel $0
  ${If} $0 != 0
    DetailPrint "Setup did not finish. The black window said why."
    Abort
  ${EndIf}
  DetailPrint "Finished"
SectionEnd
Function .onInit
  InitPluginsDir
FunctionEnd
