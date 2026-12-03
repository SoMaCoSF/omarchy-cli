# >>> somacomarchy aliases (SOM-DOC-11051) >>>
# SoMaCoSF fleet aliases — shortcuts onto the somacomarchy CLI
# (SOM-DOC-11051), which owns the fleet's real verbs. Installed
# into ~/.bashrc (and ~/.zshrc if present) by install-cli.sh,
# which owns exactly the lines between the begin/end markers and
# touches nothing outside them. This block supersedes the
# SOM-DOC-11035 block: same alias names, now routed through the
# CLI so every call is recorded with an invocation UUID.
# The direct commands the CLI wraps (from the plugin trees):
#   omarchy-shell somacomarchy.conversation open
#   omarchy-shell shell toggle <plugin-id>
#   omarchy plugin add <per-plugin repo> --enable
#   <mem plugin>/bin/mem-tail|mem-search|mem-stats
#   <tessera plugin>/bin/tessera-serve start|stop|status
#   <manager plugin>/bin/manager-fetch

# -- panel summons --
alias panel-chat='somacomarchy open conversation'
alias panel-tessera='somacomarchy open tessera'
alias panel-ryd='somacomarchy open ryd'
alias panel-forma='somacomarchy open forma'
alias panel-mem='somacomarchy open mem'
alias panel-manager='somacomarchy open manager'
alias panel-preflight='somacomarchy open preflight'

# -- fleet installs (per-plugin repos) --
alias install-tessera='somacomarchy install tessera'
alias install-ryd='somacomarchy install ryd'
alias install-conversation='somacomarchy install conversation'
alias install-mem='somacomarchy install mem'
alias install-forma='somacomarchy install forma'
alias install-manager='somacomarchy install manager'
alias install-preflight='somacomarchy install preflight'

# -- memory store verbs (installed imbuuid-mem plugin) --
alias mem-tail='somacomarchy mem tail'
alias mem-search='somacomarchy mem search'
alias mem-stats='somacomarchy mem stats'

# -- tessera serve controls --
alias tessera-start='somacomarchy serve start'
alias tessera-stop='somacomarchy serve stop'
alias tessera-status='somacomarchy serve status'

# -- manager refresh (fetch the fleet index + per-plugin repos) --
alias fleet-refresh='somacomarchy refresh'
# <<< somacomarchy aliases (SOM-DOC-11051) <<<
