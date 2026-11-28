# Claude

Covers `src/domain/service/assist/`, `ClaudeRepository` and `ClaudeView`: the predefined
requests a user can send Claude from the app.

## The requests

`AskClaude` holds the three requests the screen offers — optimize memory, clear some
space, sort the files of a folder — and hands each its own tools: `MemoryTools`,
`SpaceTools`, `FolderSortTools`. A request only ever gets the tools it is about. The
user cannot type a reply, so the system prompt tells Claude never to ask anything, and to
propose through the action tools instead.

Each request is a conversation of its own. The tools are built for it, and what they
listed is kept in that build only.

## What Claude may do

Claude reads through the app's own scans — `ListIdleProcess`, `ListOldFiles`,
`ListDuplicate`, `ListStaleDependency`, the folder's contents — and acts through the app's
own removals: `KillProcess`, `RemoveOldFile`, `RemoveDuplicate`, `RemoveStaleDependency`,
`SortFile.move`. It never reaches the filesystem or a command line any other way. Three
rules hold whatever Claude sends:

- **An action only ever reaches what a listing of this conversation returned.** A pid,
  a path or an id it did not list is refused before anything is asked, and so is the file
  a duplicate is kept as.
- **Nothing runs until the user agreed** in the dialog `confirm` opens. A no goes back to
  Claude as a no.
- **A folder sort stays inside its folder.** Only the files directly inside it move, into
  folders inside it, and a target that is absolute, hidden or climbs out with `..` is
  refused. Nothing is overwritten, and nothing is deleted.

A tool that does not like its arguments raises `ValueError`, which goes back to Claude as
an error to correct rather than running anything. `ToolArguments` describes and checks the
lists Claude passes — pids, paths, ids — the same way for every tool.

## The conversation

`ClaudeRepository` runs the loop here, on the user's computer, because the tools act on
this computer: a hosted agent would need them sent back here anyway, and would keep the
user's file and process names on Anthropic's side. It streams `claude-opus-5-5` through
the Messages API, with server side fallbacks on for a request the model declines, and
tool inputs streamed as they are written.

A turn is checked before its tools run. A refusal, or an answer cut off at the token
limit, can leave a tool call half written: neither runs. A tool input the SDK could not
parse at all is asked again, a few times. The loop stops after `MAX_TURNS`, and between
two turns when the user cancels.

The key comes from the Claude section of Settings. Left empty, the SDK looks for its own:
`ANTHROPIC_API_KEY`, or a profile left by `ant auth login`. Every failure to reach Claude —
no key, a refused key, no network, a rate limit — ends the request with a line on the
status bar rather than a dialog.
