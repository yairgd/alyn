package ui

import (
	"testing"
	"time"

	tcell "github.com/gdamore/tcell/v2"

	"github.com/yairgd/termforge"
)

func mousePress(s *StationsWidget, x, y int) {
	s.HandleEvent(tcell.NewEventMouse(x, y, tcell.ButtonPrimary, 0))
}

func mouseRelease(s *StationsWidget, x, y int) {
	s.HandleEvent(tcell.NewEventMouse(x, y, tcell.ButtonNone, 0))
}

type key struct {
	id   int
	long bool
}

// The pad acts on release like the Qt ArrawKey: < 500 ms press, longer is a long press.
func TestPadPressRelease(t *testing.T) {
	var got []key
	var pressed, toggled []int
	s := NewStationsWidget(func(i int, on bool) { toggled = append(toggled, i) },
		func(id int, long bool) { got = append(got, key{id, long}) },
		func(i int) { pressed = append(pressed, i) })
	clock := time.Unix(0, 0)
	s.now = func() time.Time { return clock }
	s.Draw(termforge.NewCanvas(termforge.NewGrid(60, 12)).WithRect(termforge.NewRect(0, 0, 60, 12)))
	px := ledCols + 4 // pad origin; each key is 3 cells wide, +1 is its centre

	click := func(x, y int, hold time.Duration) {
		mousePress(s, x, y)
		clock = clock.Add(hold)
		mouseRelease(s, x, y)
	}
	click(px+9+1, 2, 100*time.Millisecond)  // →
	click(px+12+1, 2, 100*time.Millisecond) // L: same key as →
	click(px+0+1, 2, 100*time.Millisecond)  // H: left
	click(px+6+1, 0, 100*time.Millisecond)  // K: up
	click(px+6+1, 4, 100*time.Millisecond)  // J: down
	click(px+6+1, 2, 100*time.Millisecond)  // [O]
	click(px+6+1, 2, 600*time.Millisecond)  // [O] held: long
	click(px+6+1, 1, 600*time.Millisecond)  // ↑ held: long

	want := []key{{3, false}, {3, false}, {2, false}, {1, false}, {4, false}, {0, false}, {0, true}, {1, true}}
	if len(got) != len(want) {
		t.Fatalf("got %v, want %v", got, want)
	}
	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("got %v, want %v", got, want)
		}
	}

	mousePress(s, px+9+1, 2) // press only: nothing yet
	if len(got) != len(want) {
		t.Fatal("key fired on press")
	}
	mouseRelease(s, 0, 0) // released elsewhere: the pad key still fires (Qt grabs the mouse)
	if len(got) != len(want)+1 {
		t.Fatal("key lost when released off the widget")
	}

	click(ledCols+1, 2, 50*time.Millisecond) // [P] of station 3
	mousePress(s, ledCols+1, 4)              // [P] of station 5, released elsewhere: no click
	mouseRelease(s, 0, 0)
	mousePress(s, 1, 5) // LED part of station 6 toggles connected on press
	s.PressStation(7)   // keyboard 8: same as a click on [P]
	s.Draw(termforge.NewCanvas(termforge.NewGrid(60, 12)).WithRect(termforge.NewRect(0, 0, 60, 12)))
	if !s.press[7].Selected {
		t.Fatal("[P] not shown pressed")
	}
	clock = clock.Add(flashFor)
	s.Draw(termforge.NewCanvas(termforge.NewGrid(60, 12)).WithRect(termforge.NewRect(0, 0, 60, 12)))
	if s.press[7].Selected {
		t.Fatal("[P] flash did not end")
	}
	if len(pressed) != 2 || pressed[1] != 7 {
		t.Fatalf("pressed %v", pressed)
	}
	pressed = pressed[:1]
	if len(pressed) != 1 || pressed[0] != 2 || len(toggled) != 1 || toggled[0] != 5 {
		t.Fatalf("pressed %v toggled %v", pressed, toggled)
	}
}

func TestStationsWheelScroll(t *testing.T) {
	var toggled []int
	s := NewStationsWidget(func(i int, _ bool) { toggled = append(toggled, i) }, nil, nil)
	c := termforge.NewCanvas(termforge.NewGrid(60, 5)).WithRect(termforge.NewRect(0, 0, 60, 5))
	s.Draw(c)
	s.HandleEvent(tcell.NewEventMouse(2, 2, tcell.WheelDown, 0))
	s.HandleEvent(tcell.NewEventMouse(2, 2, tcell.WheelDown, 0))
	s.Draw(c)
	mousePress(s, 1, 0) // row 2 (station 3) is now at the top
	if len(toggled) != 1 || toggled[0] != 2 {
		t.Fatalf("toggled %v, want [2]", toggled)
	}
}

func TestMatrixWheelPan(t *testing.T) {
	m := NewMatrixWidget()
	m.Draw(termforge.NewCanvas(termforge.NewGrid(30, 6)).WithRect(termforge.NewRect(0, 0, 30, 6)))
	m.HandleEvent(tcell.NewEventMouse(2, 2, tcell.WheelDown, 0))
	m.HandleEvent(tcell.NewEventMouse(2, 2, tcell.WheelRight, 0))
	if m.pan.Y != 1 || m.pan.X != 2 {
		t.Fatalf("pan %v", m.pan)
	}
	for i := 0; i < 50; i++ {
		m.HandleEvent(tcell.NewEventMouse(2, 2, tcell.WheelDown, 0))
	}
	if m.pan.Y != 16-6 {
		t.Fatalf("pan not clamped: %v", m.pan)
	}
}

// A LED toggles once per press; a drag with the button held does not toggle again.
func TestStationLEDTogglesOncePerPress(t *testing.T) {
	var toggled []int
	s := NewStationsWidget(func(i int, _ bool) { toggled = append(toggled, i) }, nil, nil)
	s.Draw(termforge.NewCanvas(termforge.NewGrid(60, 12)).WithRect(termforge.NewRect(0, 0, 60, 12)))
	mousePress(s, 1, 2)
	mousePress(s, 1, 3) // drag onto the next LED
	mouseRelease(s, 1, 3)
	if len(toggled) != 1 || toggled[0] != 2 {
		t.Fatalf("toggled %v, want [2]", toggled)
	}
}
