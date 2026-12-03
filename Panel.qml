// Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.Commons

// somacomarchy.cli panel: the carrier for the `somacomarchy`
// command (SOM-DOC-11051), wrapped as a fleet plugin
// (SOM-DOC-11055). The command ships in this tree
// byte-identical; this panel is how it gets onto the box and
// stays current — a carrier, not a surface.
//
// Tabs (the plugin panel law's organizing grammar):
//   Status  the command's install state, read from the
//           command itself: the installed copy's --version
//           answer vs the copy this tree ships, the fleet
//           data beside it, and the alias block in ~/.bashrc.
//           Install / Repair runs bin/cli-install (the 11051
//           installer carried into the plugin: backup-first,
//           marker-delimited, idempotent); Remove runs its
//           --remove, which restores.
//   State   ST1–ST5 from bin/cli-probe, plus the in-panel
//           Update button of the fleet update contract
//           (SOM-DOC-11016) against this plugin's own repo —
//           check, snapshot, install, one verdict; a build
//           ahead of the published one is never overwritten.
//   Docs    the files this tree ships, read in-panel as
//           plain text (DC1–DC4).
//
// The panel registers no chat surface of its own: the
// command's agent face already lives in the CLI itself
// (SOM-DOC-11051 — --json, invocation receipts, the
// read/act/sensitive classes). See BUILD.md.
Item {
  id: root

  property var settings: ({})

  // Host-injected by the panel Loader (shell.pluginShellFor
  // facade): summon/hide/toggle scoped to this plugin.
  property var shell: null
  property bool closingFromHost: false

  readonly property bool opened: window.visible
  property string notice: ""

  readonly property string pluginDir: {
    var url = String(Qt.resolvedUrl("."))
    return url.replace(/^file:\/\//, "")
  }
  readonly property string statePath: pluginDir + "bin/cli-state"
  readonly property string installPath: pluginDir + "bin/cli-install"
  readonly property string docsPath: pluginDir + "bin/cli-docs"
  readonly property string updateCheckPath: pluginDir + "bin/cli-update-check"
  readonly property string updatePath: pluginDir + "bin/cli-update"
  readonly property string restartPath: pluginDir + "bin/cli-restart"

  property bool settingsLoaded: false
  property bool expanded: false
  property string activeTab: "status"

  // Install / update operation state.
  property bool installing: false
  property string installOutput: ""
  property bool checking: false
  property bool updating: false
  property string lastVerdict: ""

  // Docs seat state.
  property var docsList: []
  property string docName: ""
  property string docText: ""

  function open(payloadJson) {
    window.visible = true
    probe.refresh()
  }

  function close() {
    closingFromHost = true
    window.visible = false
    closingFromHost = false
  }

  function requestClose() {
    if (shell && typeof shell.hide === "function")
      shell.hide("somacomarchy.cli")
    else window.visible = false
  }

  function applySettings() {
    if (settingsLoaded || !probe.settings) return
    settingsLoaded = true
    expanded = probe.expanded
    activeTab = probe.activeTab
    if (activeTab === "docs" && docsList.length === 0) loadDocsList()
  }

  function saveSetting(key, value) {
    stateProcess.command = [statePath, "set", key, String(value)]
    stateProcess.running = true
  }

  function setTab(name) {
    if (root.activeTab === name) return
    root.activeTab = name
    root.saveSetting("activeTab", name)
    if (name === "docs" && root.docsList.length === 0) loadDocsList()
  }

  // ---- operations -------------------------------------------------

  function runInstall(remove) {
    if (installing) return
    installing = true
    root.installOutput = ""
    installProcess.command = remove
      ? [root.installPath, "--remove"]
      : [root.installPath]
    installProcess.running = true
  }

  function checkUpdate() {
    if (checking || updating) return
    checking = true
    updateCheckProcess.running = true
  }

  function applyUpdate() {
    if (updating || checking) return
    updating = true
    root.lastVerdict = ""
    updateProcess.running = true
  }

  function restartShell() {
    restartProcess.running = true
  }

  function loadDocsList() {
    docsListProcess.running = true
  }

  function readDoc(name) {
    root.docName = name
    root.docText = "reading…"
    docsReadProcess.command = [docsPath, "read", name]
    docsReadProcess.running = true
  }

  function commandStateText() {
    var c = probe.command
    if (!c) return "the command's install state has not been read yet"
    if (c.state === "current")
      return "installed and current — " + (c.installedPath || "")
        + " answers " + (c.installedVersion || "?")
        + ", the version this tree ships"
    if (c.state === "stale")
      return "installed but stale — " + (c.installedPath || "")
        + " answers " + (c.installedVersion || "?")
        + " while this tree ships " + (c.treeVersion || "?")
        + "; Install / Repair brings it current"
    if (c.state === "unreadable")
      return "a file sits at " + (c.installedPath || "the bin path")
        + " but it does not answer as the somacomarchy command"
        + "; Install / Repair replaces it (the old file is backed up first)"
    return "not installed — no somacomarchy command in the bin dir yet; "
      + "Install / Repair puts the copy this tree ships there"
  }

  function updateStateText() {
    var u = probe.update
    if (!u || !u.plugin) return "no check has run yet — Check grades this plugin against its repo"
    var p = u.plugin
    var note = p.reason ? " · note: " + p.reason : ""
    if (p.state === "current")
      return "current — installed " + (p.current || "?") + " is the published build" + note
    if (p.state === "available")
      return "update available — installed " + (p.current || "?")
        + ", published " + (p.latest || "?") + note
    if (p.state === "ahead")
      return "ahead — installed " + (p.current || "?")
        + " is newer than the published " + (p.latest || "?")
        + "; an update is never offered for a build ahead" + note
    return "unknown — " + (p.reason || "the update state could not be graded")
  }

  Probe {
    id: probe
    intervalSec: 60
    onStatusChanged: root.applySettings()
  }

  Process {
    id: stateProcess
    running: false
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: probe.refresh()
    }
  }

  Process {
    id: installProcess
    running: false
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        root.installing = false
        root.installOutput = String(text || "")
        probe.refresh()
      }
    }
  }

  Process {
    id: updateCheckProcess
    running: false
    command: [root.updateCheckPath]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        root.checking = false
        probe.refresh()
      }
    }
  }

  Process {
    id: updateProcess
    running: false
    command: [root.updatePath]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        root.updating = false
        var lines = String(text || "").split("\n")
        var verdict = ""
        for (var i = lines.length - 1; i >= 0; i--) {
          if (lines[i].indexOf("verdict:") === 0) {
            verdict = lines[i].substring("verdict:".length).trim()
            break
          }
        }
        root.lastVerdict = verdict !== "" ? verdict
          : "the update ended without a verdict — see the plugin state log"
        probe.refresh()
      }
    }
  }

  Process {
    id: restartProcess
    running: false
    command: [root.restartPath]
    stdout: StdioCollector { waitForEnd: true }
  }

  Process {
    id: docsListProcess
    running: false
    command: [root.docsPath, "list"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        try {
          var parsed = JSON.parse(String(text || ""))
          root.docsList = (parsed && parsed.docs) || []
        } catch (e) {
          root.docsList = []
        }
      }
    }
  }

  Process {
    id: docsReadProcess
    running: false
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: root.docText = String(text || "")
    }
  }

  FloatingWindow {
    id: window
    title: "CLI"
    color: Color.popups.background
    implicitWidth: Math.min(root.expanded ? 900 : 680,
      Screen.width > 0 ? Screen.width - 40 : 680)
    implicitHeight: Math.min(root.expanded ? 940 : 720,
      Screen.height > 0 ? Screen.height - 60 : 720)
    visible: false

    onVisibleChanged: {
      if (!visible && !root.closingFromHost) root.requestClose()
    }

    Rectangle {
      anchors.fill: parent
      color: Color.popups.background
      radius: Style.cornerRadius
      focus: true
      Keys.onEscapePressed: root.requestClose()

      Flickable {
        id: flick
        anchors.fill: parent
        anchors.margins: Style.space(16)
        contentWidth: width
        contentHeight: panelCol.implicitHeight
        clip: true
        interactive: contentHeight > height
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

        ColumnLayout {
          id: panelCol
          width: flick.width
          spacing: Style.space(10)

          // ---- header chrome (stays above the tab bar) ----
          RowLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)

            Canvas {
              id: hexMark
              width: 22
              height: 22
              property bool live: probe.command
                && probe.command.state === "current"
              onLiveChanged: requestPaint()
              onPaint: {
                var ctx = getContext("2d")
                ctx.reset()
                var w = width, h = height, cx = w / 2, cy = h / 2
                var r = Math.min(w, h) / 2 - 1
                ctx.beginPath()
                for (var i = 0; i < 6; i++) {
                  var a = Math.PI / 3 * i - Math.PI / 2
                  var x = cx + r * Math.cos(a), y = cy + r * Math.sin(a)
                  if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
                }
                ctx.closePath()
                ctx.fillStyle = live ? "#C9A227"
                  : Qt.darker(Color.foreground, 1.8)
                ctx.fill()
              }
            }

            Text {
              text: "CLI"
              color: Color.foreground
              font.pixelSize: Style.font.title || Style.font.body
              font.bold: true
            }

            Text {
              Layout.fillWidth: true
              text: probe.command
                ? ("somacomarchy " + (probe.command.treeVersion || "?")
                   + " · " + probe.command.state)
                : "reading the command's state…"
              color: Qt.darker(Color.foreground, 1.5)
              font.pixelSize: Style.font.caption
            }

            Button {
              text: root.expanded ? "Shrink" : "Expand"
              onClicked: {
                root.expanded = !root.expanded
                root.saveSetting("expanded", root.expanded)
              }
            }
          }

          Text {
            Layout.fillWidth: true
            text: "The carrier for the somacomarchy command: one command "
              + "over the whole fleet — menu, subcommands, --json for agents. "
              + "This panel installs it, repairs it, and keeps this plugin "
              + "current; the command itself is SOM-DOC-11051 and ships in "
              + "this tree unchanged."
            color: Qt.darker(Color.foreground, 1.4)
            font.pixelSize: Style.font.caption
            wrapMode: Text.Wrap
          }

          // ---- tab bar ----
          RowLayout {
            Layout.fillWidth: true
            spacing: Style.space(4)

            Button {
              text: "Status"
              font.bold: root.activeTab === "status"
              onClicked: root.setTab("status")
            }
            Button {
              text: "State"
              font.bold: root.activeTab === "state"
              onClicked: root.setTab("state")
            }
            Button {
              text: "Docs"
              font.bold: root.activeTab === "docs"
              onClicked: root.setTab("docs")
            }

            Item { Layout.fillWidth: true }

            Button {
              text: root.installing ? "Working…" : "Install / Repair"
              enabled: !root.installing
                && probe.command && probe.command.state !== "current"
              onClicked: root.runInstall(false)
            }
          }

          // ================= Status tab =================
          ColumnLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)
            visible: root.activeTab === "status"

            GroupBox {
              Layout.fillWidth: true
              title: "The command"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Text {
                  Layout.fillWidth: true
                  text: root.commandStateText()
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: probe.command
                    ? ("fleet data beside the command: "
                       + probe.command.fleetData
                       + " · alias block in ~/.bashrc: "
                       + probe.command.aliases)
                    : ""
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }

            RowLayout {
              spacing: Style.space(6)

              Button {
                text: root.installing ? "Working…" : "Install / Repair"
                enabled: !root.installing
                onClicked: root.runInstall(false)
              }
              Button {
                text: "Remove"
                enabled: !root.installing
                  && probe.command
                  && probe.command.state !== "absent"
                onClicked: root.runInstall(true)
              }
            }

            Text {
              Layout.fillWidth: true
              visible: !!root.installOutput
              text: root.installOutput
              color: Qt.darker(Color.foreground, 1.3)
              font.pixelSize: Style.font.caption
              wrapMode: Text.Wrap
            }

            Text {
              Layout.fillWidth: true
              text: "Install / Repair runs bin/cli-install from this tree: "
                + "the command and its fleet.json land in ~/.local/bin "
                + "(a replaced, differing file is backed up first), and "
                + "the alias block rides the same installer into ~/.bashrc "
                + "(and ~/.zshrc where one exists), between its markers "
                + "only. Remove strips both and restores the rc files; "
                + "the command's invocation log is never touched. After "
                + "this plugin updates, run Install / Repair once so the "
                + "command on the box matches the tree."
              color: Qt.darker(Color.foreground, 1.5)
              font.pixelSize: Style.font.caption
              wrapMode: Text.Wrap
            }
          }

          // ================= State tab =================
          ColumnLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)
            visible: root.activeTab === "state"

            GroupBox {
              Layout.fillWidth: true
              title: "Identity"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Text {
                  Layout.fillWidth: true
                  text: (probe.plugin.id || "somacomarchy.cli")
                    + " · version " + (probe.plugin.version || "?")
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: "repo: " + (probe.plugin.repo || "")
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "Update — this plugin, from its own repo"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(4)

                Text {
                  Layout.fillWidth: true
                  text: root.updateStateText()
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                RowLayout {
                  spacing: Style.space(6)

                  Button {
                    text: root.checking ? "Checking…" : "Check"
                    enabled: !root.checking && !root.updating
                    onClicked: root.checkUpdate()
                  }
                  Button {
                    text: root.updating ? "Updating…" : "Update"
                    enabled: !root.updating && !root.checking
                      && probe.update && probe.update.plugin
                      && probe.update.plugin.state === "available"
                    onClicked: root.applyUpdate()
                  }
                  Button {
                    text: "Restart shell"
                    onClicked: root.restartShell()
                  }
                }
                Text {
                  Layout.fillWidth: true
                  visible: !!root.lastVerdict
                  text: root.lastVerdict
                  color: Qt.darker(Color.foreground, 1.3)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: "The check grades from bytes: the repo clone fetched in "
                    + "the check run is the authority; the manifest fetch is "
                    + "advisory, and a lagging fetch is noted, never a veto. "
                    + "A build ahead of the published one is a fact, never an "
                    + "update offer."
                  color: Qt.darker(Color.foreground, 1.5)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "Health — what this panel owns"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Text {
                  Layout.fillWidth: true
                  text: root.commandStateText()
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: probe.records
                    ? (probe.records.logPresent
                       ? "the command's invocation log is present — "
                         + "every call the command has run is receipted there"
                       : "the command's invocation log is absent — "
                         + "the command has not run on this box yet, "
                         + "or its state was cleared")
                    : ""
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "State footprint"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Text {
                  Layout.fillWidth: true
                  text: probe.footprint
                    ? (probe.footprint.stateDir + " · "
                       + probe.footprint.bytes + " bytes")
                    : "unread"
                  color: Color.foreground
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                Repeater {
                  model: probe.footprint && probe.footprint.contents
                    ? probe.footprint.contents : []

                  delegate: Text {
                    Layout.fillWidth: true
                    text: String(modelData.name || "") + " — "
                      + String(modelData.bytes || 0) + " bytes"
                    color: Qt.darker(Color.foreground, 1.4)
                    font.pixelSize: Style.font.caption
                  }
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "Records"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Text {
                  Layout.fillWidth: true
                  text: probe.records
                    ? (probe.records.invocations
                       + " invocation(s) receipted in the command's own log")
                    : "unread"
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: probe.records
                    ? String(probe.records.invocationLog || "")
                    : ""
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "Last verdicts"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Repeater {
                  model: probe.verdicts

                  delegate: Text {
                    Layout.fillWidth: true
                    text: String(modelData || "")
                    color: Qt.darker(Color.foreground, 1.3)
                    font.pixelSize: Style.font.caption
                    wrapMode: Text.Wrap
                  }
                }
                Text {
                  Layout.fillWidth: true
                  visible: probe.verdicts.length === 0
                  text: "none yet"
                  color: Qt.darker(Color.foreground, 1.5)
                  font.pixelSize: Style.font.caption
                }
              }
            }
          }

          // ================= Docs tab =================
          ColumnLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)
            visible: root.activeTab === "docs"

            RowLayout {
              Layout.fillWidth: true
              spacing: Style.space(6)

              Repeater {
                model: root.docsList

                delegate: Button {
                  text: String(modelData.name || "")
                  font.bold: root.docName === String(modelData.name || "")
                  onClicked: root.readDoc(String(modelData.name || ""))
                }
              }
            }

            Text {
              Layout.fillWidth: true
              visible: !!root.docName
              text: root.docsList.length > 0
                ? docGloss(root.docName)
                : ""
              color: Qt.darker(Color.foreground, 1.4)
              font.pixelSize: Style.font.caption
              wrapMode: Text.Wrap
            }

            TextEdit {
              Layout.fillWidth: true
              Layout.preferredHeight: 520
              visible: !!root.docName
              text: root.docText
              readOnly: true
              wrapMode: TextEdit.Wrap
              color: Color.foreground
              font.pixelSize: Style.font.caption
              selectByMouse: true
            }

            Text {
              Layout.fillWidth: true
              visible: !root.docName
              text: "Pick a document. The panel reads the files this tree "
                + "ships, as plain text — no rendered markdown, stated "
                + "plainly rather than faked."
              color: Qt.darker(Color.foreground, 1.5)
              font.pixelSize: Style.font.body
              wrapMode: Text.Wrap
            }
          }
        }
      }
    }
  }

  function docGloss(name) {
    for (var i = 0; i < root.docsList.length; i++)
      if (root.docsList[i].name === name)
        return String(root.docsList[i].gloss || "")
    return ""
  }
}
