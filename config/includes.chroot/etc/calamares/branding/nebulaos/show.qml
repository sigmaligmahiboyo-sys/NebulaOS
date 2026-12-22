import QtQuick 2.15
import calamares.slideshow 1.0

Presentation {
    id: presentation
    Rectangle { anchors.fill: parent; color: "#16132b"; z: -1 }
    Timer { interval: 6000; running: true; repeat: true; onTriggered: presentation.goToNextSlide() }
    Slide {
        Rectangle {
            anchors.fill: parent
            radius: 18
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#2a1a63" }
                GradientStop { position: 1.0; color: "#0b0920" }
            }
            Column {
                anchors.centerIn: parent
                width: parent.width * 0.85
                spacing: 18
                Image { source: "logo.svg"; width: 90; height: 90; sourceSize.width: 180; anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "A desktop of its own"; color: "#ffffff"; font.pixelSize: 30; font.bold: true; width: parent.width; horizontalAlignment: Text.AlignHCenter }
                Text { text: "Nebula DE: your own taskbar, start menu and app folders."; color: "#c4b5fd"; font.pixelSize: 17; width: parent.width; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter }
            }
        }
    }
    Slide {
        Rectangle {
            anchors.fill: parent
            radius: 18
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#2a1a63" }
                GradientStop { position: 1.0; color: "#0b0920" }
            }
            Column {
                anchors.centerIn: parent
                width: parent.width * 0.85
                spacing: 18
                Image { source: "logo.svg"; width: 90; height: 90; sourceSize.width: 180; anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "Make it yours"; color: "#ffffff"; font.pixelSize: 30; font.bold: true; width: parent.width; horizontalAlignment: Text.AlignHCenter }
                Text { text: "Pick a vibe, or press one button to paint a brand new sky."; color: "#c4b5fd"; font.pixelSize: 17; width: parent.width; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter }
            }
        }
    }
    Slide {
        Rectangle {
            anchors.fill: parent
            radius: 18
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#2a1a63" }
                GradientStop { position: 1.0; color: "#0b0920" }
            }
            Column {
                anchors.centerIn: parent
                width: parent.width * 0.85
                spacing: 18
                Image { source: "logo.svg"; width: 90; height: 90; sourceSize.width: 180; anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "Meet Nova"; color: "#ffffff"; font.pixelSize: 30; font.bold: true; width: parent.width; horizontalAlignment: Text.AlignHCenter }
                Text { text: "A tiny companion on your taskbar who naps when your PC is quiet."; color: "#c4b5fd"; font.pixelSize: 17; width: parent.width; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter }
            }
        }
    }
    Slide {
        Rectangle {
            anchors.fill: parent
            radius: 18
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#2a1a63" }
                GradientStop { position: 1.0; color: "#0b0920" }
            }
            Column {
                anchors.centerIn: parent
                width: parent.width * 0.85
                spacing: 18
                Image { source: "logo.svg"; width: 90; height: 90; sourceSize.width: 180; anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "Get apps in one click"; color: "#ffffff"; font.pixelSize: 30; font.bold: true; width: parent.width; horizontalAlignment: Text.AlignHCenter }
                Text { text: "The App Store has games, creative tools and more."; color: "#c4b5fd"; font.pixelSize: 17; width: parent.width; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter }
            }
        }
    }
    Slide {
        Rectangle {
            anchors.fill: parent
            radius: 18
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#2a1a63" }
                GradientStop { position: 1.0; color: "#0b0920" }
            }
            Column {
                anchors.centerIn: parent
                width: parent.width * 0.85
                spacing: 18
                Image { source: "logo.svg"; width: 90; height: 90; sourceSize.width: 180; anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "Stay in the zone"; color: "#ffffff"; font.pixelSize: 30; font.bold: true; width: parent.width; horizontalAlignment: Text.AlignHCenter }
                Text { text: "Focus mode hushes notifications and times your session."; color: "#c4b5fd"; font.pixelSize: 17; width: parent.width; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter }
            }
        }
    }
    Slide {
        Rectangle {
            anchors.fill: parent
            radius: 18
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#2a1a63" }
                GradientStop { position: 1.0; color: "#0b0920" }
            }
            Column {
                anchors.centerIn: parent
                width: parent.width * 0.85
                spacing: 18
                Image { source: "logo.svg"; width: 90; height: 90; sourceSize.width: 180; anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "Almost there"; color: "#ffffff"; font.pixelSize: 30; font.bold: true; width: parent.width; horizontalAlignment: Text.AlignHCenter }
                Text { text: "Sit back. NebulaOS is moving in."; color: "#c4b5fd"; font.pixelSize: 17; width: parent.width; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter }
            }
        }
    }
}
