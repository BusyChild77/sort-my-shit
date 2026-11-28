# Desktop identity

A window carries two names. `DesktopIdentity.NAME` — "Sort My Shit" — is the one the user
reads, in the title bar and under the icon. `DesktopIdentity.APPLICATION` is the one the
desktop matches against the launcher the app was started from, and it is the reason the
window is built in `DesktopIdentity.window()` rather than in `Main`: a class name can only
be handed to Tk as the window is created, and left alone Tk uses `Tk`, which matches no
launcher and puts the window on the dock under a second icon labelled "Tk".

**Tk title cases the class name it is given**, so what ends up in `WM_CLASS` is
`DesktopIdentity.window_class()` and not `APPLICATION` itself. That is the string
`StartupWMClass` carries in `packaging/SortMyShit.desktop`, and the two only meet on an
exact match. macOS reads the bundle rather than the window, so `NAME` is repeated as
`CFBundleName` / `CFBundleDisplayName` in `SortMyShit.spec`, and Windows reads the
executable's version information, where it is repeated as `FileDescription` — the name
Task Manager lists the process under — and `ProductName`. **All of them are held together
by `DesktopIdentityTest`** — nothing fails loudly when they drift, the app simply appears
twice on the dock. Windows is left to group by the executable itself: an explicit
AppUserModelID with no installed shortcut carrying the same one would split the window
from a pinned launcher, which is the bug being fixed here.

## The input method

`DesktopIdentity.window()` opens the window with `XMODIFIERS` set to `@im=none`, Xlib's own
input method, and puts the user's back straight after. **That one line is what makes the
interface fast on a Linux desktop.** Tk opens an input context for every widget it maps,
and closes it when the widget is destroyed; with the IBus server GNOME sets up
(`XMODIFIERS=@im=ibus`), each of those is a round trip to another process, tens of
milliseconds apiece. A page of fifty results took five seconds to draw, ticking forty
thousand of them twenty, and closing the window eight; on Xlib's own method all of it is
milliseconds, see [benchmark.md](benchmark.md).

Dead keys and compose sequences keep working: Xlib reads the same tables IBus does. What is
given up is IBus composing inside this app's own fields — Chinese, Japanese or Korean typed
through an input method — where a path can still be pasted or browsed to. The variable is
put back once the window exists, so a browser or a package manager the app starts keeps
the user's input method; Tk reads it once, while the window is created, and never again.
On Windows and macOS Tk uses no X input method, and the variable means nothing.
