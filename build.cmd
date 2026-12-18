@echo off
setlocal
cd /d "%~dp0"
set "src=%CD%"
if not defined SF_BUILD_DIR set "SF_BUILD_DIR=%src%\build"
if not exist "%SF_BUILD_DIR%\bin" mkdir "%SF_BUILD_DIR%\bin" || exit /b 1
set "flags=/nologo /std:c++17 /O2 /MT /EHsc /W4 /I"%src%\pixelgrid" /DWIN32_LEAN_AND_MEAN /DNOMINMAX"
pushd "%SF_BUILD_DIR%" || exit /b 1
cl %flags% /LD "%src%\pixelgrid\stageflight.cpp" /Febin\stageflight-grid.dll /link /IMPLIB:grid.lib || goto fail
cl %flags% "%src%\pixelgrid\main.cpp" grid.lib /Febin\pixelgrid-stageflight.exe || goto fail
cl %flags% "%src%\tests\receiver.cpp" grid.lib /Febin\receiver-test.exe || goto fail
if /i "%~1"=="grid" goto done
if not exist "%OBS_LIB%" (
echo Set OBS_LIB, OBS_INCLUDE and OBS_CONFIG as described in README.md.
goto fail
)
cl %flags% /LD /external:I"%OBS_INCLUDE%" /external:I"%OBS_CONFIG%" /external:W0 "%src%\obs\source.cpp" "%OBS_LIB%" grid.lib ws2_32.lib /Febin\drex-stageflight.dll /link /IMPLIB:obs-stageflight.lib || goto fail
:done
popd
exit /b 0
:fail
popd
exit /b 1
