import QtQuick

// One glowing surface. Used for the full-window backdrop (panel: false) and for every glass panel
// in Flow mode (panel: true). Draw your content as siblings ABOVE it (it sits at z: -1).
// If shaders are not available (software renderer, very old GPU) a plain gradient is shown instead.
Item {
    id: gs
    z: -1
    property bool panel: true
    property real cornerRadius: 14
    property real pad: panel ? 16 : 0
    property real clock: UI.clock        // seconds (shared animation clock)
    property var pal: FlowPalettes[cfg.flowPalette] || FlowPalettes["drift"]   // { base, c: [5 colours], ... }
    property real intensity: 0.8         // colour strength inside the surface (scaled by the user's Glow setting)
    property real fill: 0.80             // glass opacity (panels)
    property real rim: 1.0               // border + outer glow (panels)
    property real pulse: 0               // audio level 0..1 (backdrop)
    property real seed: 0
    // Panels glow all the time at their quiet resting level. When the pointer is over one it comes
    // alive: the rim brightens and breathes. hoverOnly: true keeps it dark until hovered.
    property bool hoverOnly: false
    property bool always: false          // (old name, kept: has no effect now)
    property bool hovered: false
    property real life: hovered ? 1 : 0
    Behavior on life { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
    property real breath: 0
    SequentialAnimation on breath {
        running: gs.hovered && gs.panel && gs.visible
        loops: Animation.Infinite
        NumberAnimation { to: 1; duration: 950; easing.type: Easing.InOutSine }
        NumberAnimation { to: 0; duration: 950; easing.type: Easing.InOutSine }
    }
    readonly property real heat: (!panel || !hoverOnly) ? 1 : life

    property point pointer: Qt.point(0.5, 0.5)
    readonly property real k: cfg.flowIntensity
    // backdrop ingredients come from the palette
    readonly property real ring: (!panel && pal) ? pal.ring : 0
    readonly property real ribs: (!panel && pal) ? pal.ribs : 0
    readonly property real arc: (!panel && pal) ? pal.arc : 0
    readonly property real mesh: panel ? 1 : (pal ? pal.mesh : 1)
    readonly property real grain: (pal ? pal.grain : 0.05) * (panel ? 0.45 : 1.0)
    // the shader needs a GPU scene graph; the software renderer (and a failed compile) get the plain gradient
    readonly property bool shaderOk: GraphicsInfo.api !== GraphicsInfo.Software && se.status !== ShaderEffect.Error

    readonly property color cBase: pal ? pal.base : "#07040c"
    readonly property color col0: pal ? pal.c[0] : "#ff2fa3"
    readonly property color col1: pal ? pal.c[1] : "#ff8a1f"
    readonly property color col2: pal ? pal.c[2] : "#2f6bff"
    readonly property color col3: pal ? pal.c[3] : "#8a2cff"
    readonly property color col4: pal ? pal.c[4] : "#ff4d2e"

    HoverHandler { id: hh; enabled: gs.panel; onHoveredChanged: gs.hovered = hovered }

    // idle state of a panel: flat, quiet, with a thin tinted hairline
    Rectangle {
        anchors.fill: parent
        visible: gs.panel && gs.hoverOnly && gs.heat < 0.999
        radius: gs.cornerRadius
        color: Qt.rgba(gs.cBase.r * 0.6 + 0.035, gs.cBase.g * 0.6 + 0.035, gs.cBase.b * 0.6 + 0.04, gs.fill * 0.96)
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, 0.09)
    }

    ShaderEffect {
        id: se
        opacity: gs.heat
        visible: gs.width > 0 && gs.height > 0 && gs.heat > 0.004
        x: -gs.pad; y: -gs.pad
        width: gs.width + 2 * gs.pad
        height: gs.height + 2 * gs.pad
        blending: true
        fragmentShader: Qt.resolvedUrl("shaders/glow.frag.qsb")

        property real time: gs.clock
        property real intensity: gs.intensity * gs.k * (1 + 0.35 * gs.life + 0.12 * gs.life * gs.breath)
        property real grain: gs.grain
        property real ring: gs.ring
        property real ribs: gs.ribs
        property real pulse: gs.pulse
        property real radiusPx: gs.cornerRadius
        property real rim: gs.rim * gs.k * (1 + 0.75 * gs.life + 0.2 * gs.life * gs.breath)
        property real panel: gs.panel ? 1 : 0
        property real padPx: gs.pad
        property real seed: gs.seed
        property real fillA: gs.fill
        property real arcA: gs.arc
        property real meshA: gs.mesh
        property real pad0: 0
        property size sizePx: Qt.size(width, height)
        property point pointer: gs.pointer
        property color base: gs.cBase
        property color c0: gs.col0
        property color c1: gs.col1
        property color c2: gs.col2
        property color c3: gs.col3
        property color c4: gs.col4
    }

    // fallback when the shader cannot run
    Rectangle {
        anchors.fill: parent
        visible: !gs.shaderOk && gs.width > 0 && gs.heat > 0.004
        opacity: gs.heat
        radius: gs.panel ? gs.cornerRadius : 0
        border.width: gs.panel ? 1 : 0
        border.color: Qt.rgba(gs.col0.r, gs.col0.g, gs.col0.b, 0.6)
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: Qt.darker(gs.col0, gs.panel ? 3.6 : 2.2) }
            GradientStop { position: 0.5; color: Qt.darker(gs.col2, gs.panel ? 4.0 : 2.6) }
            GradientStop { position: 1.0; color: Qt.darker(gs.col1, gs.panel ? 3.6 : 2.2) }
        }
    }
}
