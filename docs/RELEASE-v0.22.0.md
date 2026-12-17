# Release v0.22.0 — the Panel is easy to read now

## Was sich ändert

Der Panel under *Settings > Devices & services* wa hard to read the time
before: die Checkbox took the Width of a Field, so laeret they Bands across
the Page. In die Tables could one follow one Line not, and one could see not,
in which Form one stood. Functions nothing different now; the Look only.

- **One Tick is a Box.** An Checkbox is a Box of 20px the now: outlined when
  off, filled in the Colour of your Theme when on. Beside stands its Label.
  The Width of a Field reaches it not more. At a Screen that gets touched
  becomes the Box 26px big, so needs a Finger not to aim.
- **Die Tables can be followed.** Eevery second Row is tinted and the Row
  under your Pointer is highlighted — your Eye can hold one Line. Der Columns
  of the Ticks and of the Numbers are narrow and centered, so keeps the Text
  the Page. „On“ and „Off“ are little Pills the now, a Column of them can be
  read at one.
- **The Fields line up.** Every Field of the Toolbar has the same Height,
  above its Field the Label; a Number is as wide as needed only.
- **The Form you are filling in is a Card** with an accent Border, the
  Question before a Deleting is a Card with an error Border. The State of the
  Page is visible now, not guessed.
- **The Tab bar says where you are.** The Page you are on gets the coloured
  Underline; the other Tabs answer when comes your Pointer.
- **The Panel uses the design tokens of the Cards** of the Dashboard: der
  same Radius, the same touch targets, the same Colours. A dark Theme stays
  dark and through comes your accent Colour.
- **At narrow Screens** gets less Padding and a slightly smaller Table — on a
  Phone fits still the Page.

## Update

Über den Marketplace aktualisieren, Home Assistant neu starten und den Browser
neu laden. Neben „LernTausch“ oben muss **v0.22.0** stehen — steht dort eine
ältere Zahl, zeigt noch die alter Side.

## Geprüft

- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` and the Build of the
  Frontend-Modul; without one Error parses the Stylesheet.
- The Picker on the Seite „Übungen“ offers the tasks as Ticks that wrap — not
  forced with a Line break one Line per Task no more.
- Der Columns of Ticks and Numbers got their Marker class; the Selection, the
  Task-Sets, the Import and the Generator still behave like before — changed
  no Command and no Field.
