import QtQuick

// The shared Flow-mode gradient: three colours that slowly rotate through the palette.
// `dim` darkens it (use > 0 behind white text).
Gradient {
    property real dim: 0
    orientation: Gradient.Horizontal
    GradientStop { position: 0.0;  color: dim > 0 ? Qt.darker(UI.gA, 1 + dim) : UI.gA }
    GradientStop { position: 0.55; color: dim > 0 ? Qt.darker(UI.gB, 1 + dim) : UI.gB }
    GradientStop { position: 1.0;  color: dim > 0 ? Qt.darker(UI.gC, 1 + dim) : UI.gC }
}
