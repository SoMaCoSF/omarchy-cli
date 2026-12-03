import QtQuick

// somacomarchy.cli service: the headless owner of the carrier
// probe.
//
// Mounted at startup (manifest keepLoaded: true). It keeps the
// probe warm so the panel opens on the command's current
// install state. It owns no lifecycle of its own: the command
// is installed, repaired, and removed only from the panel, on
// the operator's tap — the service never installs or updates
// anything on its own.
Item {
  id: root
  visible: false

  property var settings: ({})

  Probe {
    id: probe
    intervalSec: 60
  }

  // State mirrors, for anything the host lets look this service up.
  readonly property var status: probe.status
  readonly property var command: probe.command

  function refresh() {
    probe.refresh()
  }
}
