package ui

import (
	"fmt"
	"time"

	tcell "github.com/gdamore/tcell/v2"

	"github.com/yairgd/termforge"

	"github.com/yairgd/alyn-go/internal/sim"
)

// ledCols is the width of the " n ●" part of a row, the click target that toggles connected;
// the [P] button follows it.
const ledCols = 5

// StationsWidget lists the 8 station LEDs. A blinking LED alternates between
// filled and empty with the MCU's blink phase; a disconnected one shows an X.
// Clicking a LED toggles connected (the Qt LED widget did the same).
type StationsWidget struct {
	termforge.BaseWidget
	st          [sim.Stations]sim.Station
	onToggle    func(station int, on bool)
	pad         []padKey                       // MCU key buttons
	led         [sim.Stations]*termforge.Label // " n " + the LED glyph; a click toggles connected
	press       [sim.Stations]*termforge.Label
	labels      termforge.WidgetList // every LED, [P] and pad label; HandleEvent forwards to it
	onKey       func(id int, long bool)
	onPress     func(station int)
	downKey     int       // pad key under the press, -1 none
	downStation int       // [P] under the press, -1 none
	downAt      time.Time // when the press began
	now         func() time.Time
	flashUntil  [sim.Stations]time.Time // [P] shown pressed until then
	pan         termforge.Point         // content cell shown at the pane's top-left
	pane        termforge.Rect          // screen rect of the pane at the last Draw
	held        bool                    // primary button down at the previous mouse event
}

// contentH is the full height of the stations content (LED rows, pad and hint lines).
const contentH = sim.Stations + 2

// longPress is the Qt ArrawKey threshold: a key held this long (press to release) is a long
// press, shorter is a normal press.
const longPress = 500 * time.Millisecond

// flashFor is how long a [P] button shows as pressed after it fired.
const flashFor = 200 * time.Millisecond

// padKey is one clickable key of the pad: an MCU key id, short or long press, at a cell
// offset from the pad origin.
type padKey struct {
	label  *termforge.Label
	dx, dy int
}

// Like the Qt ArrawKey/P buttons, the pad keys act on release: held < 500 ms is a press, longer
// a long press. onKey runs with the MCU key id (0 ok, 1 up, 2 left, 3 right, 4 down).
// onPress runs with the station of a [P] button clicked (pressed and released on it).
func NewStationsWidget(onToggle func(station int, on bool), onKey func(id int, long bool), onPress func(station int)) *StationsWidget {
	s := &StationsWidget{
		BaseWidget: termforge.BaseWidget{PaneName: "Stations"},
		onToggle:   onToggle,
		onKey:      onKey,
		onPress:    onPress,
		downKey:    -1, downStation: -1,
		now: time.Now,
	}
	for i := range s.led {
		i := i
		l := termforge.NewLabel(fmt.Sprintf(" %d ", i+1))
		l.OnClick = func() {
			if s.onToggle != nil {
				s.onToggle(i, !s.st[i].Connected)
			}
		}
		s.led[i] = l
		s.labels.Add(l)
	}
	for i := range s.press {
		i := i
		l := termforge.NewLabel("[P]")
		l.Style = tcell.StyleDefault.Foreground(tcell.ColorWhite).Background(tcell.ColorDarkSlateGray).Bold(true)
		l.Active = tcell.StyleDefault.Foreground(tcell.ColorBlack).Background(tcell.ColorWhite).Bold(true)
		l.OnClick = func() { s.downStation, s.downAt = i, s.now() }
		s.press[i] = l
		s.labels.Add(l)
	}
	short := tcell.StyleDefault.Foreground(tcell.ColorWhite).Background(tcell.ColorDarkSlateGray).Bold(true)
	long := tcell.StyleDefault.Foreground(tcell.ColorSilver).Background(tcell.ColorDarkSlateGray)
	for _, k := range []struct {
		text   string
		id     int
		isLong bool
		dx, dy int
	}{
		{" K ", 1, true, 6, 0}, {" ↑ ", 1, false, 6, 1},
		{" H ", 2, true, 0, 2}, {" ← ", 2, false, 3, 2}, {"[O]", 0, false, 6, 2}, {" → ", 3, false, 9, 2}, {" L ", 3, true, 12, 2},
		{" ↓ ", 4, false, 6, 3}, {" J ", 4, true, 6, 4},
	} {
		k := k
		l := termforge.NewLabel(k.text)
		l.Style = short
		if k.isLong {
			l.Style = long
		}
		l.OnClick = func() { s.downKey, s.downAt = k.id, s.now() }
		s.pad = append(s.pad, padKey{l, k.dx, k.dy})
		s.labels.Add(l)
	}
	return s
}

// SetFrame runs on the UI thread.
func (s *StationsWidget) SetFrame(f sim.Frame) { s.st = f.Stations }

// ScrollBy moves the content up (negative) or down by n rows, clamped to the pane.
func (s *StationsWidget) ScrollBy(n int) {
	s.pan.Y = max(0, min(s.pan.Y+n, contentH-s.pane.H()))
}

// The wheel scrolls the content; every hit rect (LED rows, [P], pad) is taken from the scrolled
// Draw, so clicks follow it. The layout gives the widget the whole click: the press (it was just
// focused), the drag and the release, even one that ends outside the pane.
func (s *StationsWidget) HandleEvent(ev tcell.Event) {
	m, ok := ev.(*tcell.EventMouse)
	if !ok {
		return
	}
	switch b := m.Buttons(); {
	case b&tcell.WheelUp != 0:
		s.ScrollBy(-1)
	case b&tcell.WheelDown != 0:
		s.ScrollBy(1)
	}
	s.click(m)
}

// click acts on the edges of the primary button: a press is seen by the labels (a LED toggles
// itself, a [P] or pad key notes the press), a release fires what the press noted.
func (s *StationsWidget) click(m *tcell.EventMouse) {
	x, y := m.Position()
	primary := m.Buttons()&tcell.ButtonPrimary != 0
	press, release := primary && !s.held, !primary && s.held
	s.held = primary
	if press {
		s.downKey, s.downStation = -1, -1 // forget a press whose release was lost
	}
	s.labels.HandleEvent(m)
	if release {
		s.releaseAt(x, y)
	}
}

// releaseAt ends a press: the pad key under it fires (short or long), and a [P] fires when the
// release is still on it.
func (s *StationsWidget) releaseAt(x, y int) {
	if s.downKey >= 0 {
		s.onKey(s.downKey, s.now().Sub(s.downAt) >= longPress)
	}
	if i := s.downStation; i >= 0 && s.pane.Contains(x, y) && s.press[i].Rect().Contains(x, y) {
		s.PressStation(i)
	}
	s.downKey, s.downStation = -1, -1
}

// PressStation presses station i's button, the same as a click on its [P]; the keyboard's 1-8
// call it too.
func (s *StationsWidget) PressStation(i int) {
	s.onPress(i)
	s.flashUntil[i] = s.now().Add(flashFor)
}

func (s *StationsWidget) Draw(c termforge.Canvas) {
	s.pane = c.Rect()
	s.ScrollBy(0)                              // re-clamp after a resize
	c = c.WithRect(c.Rect()).WithOrigin(s.pan) // pane is the clip before the origin moves
	for i, st := range s.st {
		color := tcell.NewRGBColor(int32(st.R), int32(st.G), int32(st.B))
		glyph, style := '●', tcell.StyleDefault.Foreground(color)
		switch {
		case !st.Connected:
			glyph, style = '✕', tcell.StyleDefault.Foreground(tcell.ColorGray)
		case st.Blink && !st.On:
			glyph = '○'
		}
		s.led[i].Draw(c.WithRect(c.ChildRect(0, i, ledCols, 1)))
		c.SetContent(3, i, glyph, style) // over the label's blank cell
		s.press[i].Selected = s.now().Before(s.flashUntil[i])
		s.press[i].Draw(c.WithRect(c.ChildRect(ledCols, i, 3, 1)))
	}
	s.drawPad(c, ledCols+4)
	c.Print(0, sim.Stations+1, tcell.StyleDefault.Foreground(tcell.ColorGray), " 1-8 button")
}

// drawPad draws the MCU keys as labels. Each arm (letter + arrow) is one key; hold it for a long press.
func (s *StationsWidget) drawPad(c termforge.Canvas, x int) {
	for _, k := range s.pad {
		k.label.Draw(c.WithRect(c.ChildRect(x+k.dx, k.dy, 3, 1)))
	}
	gray := tcell.StyleDefault.Foreground(tcell.ColorGray)
	c.Print(x, 6, gray, "click: press, hold 0.5s: long")
	c.Print(x, 7, gray, "keys: arrows/Enter, H J K L O long")
}
