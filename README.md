# bus-client

Stdlib Python client for an **append-only TSV coordination log** — a minimal
message bus with columns `timestamp<TAB>sender<TAB>recipient<TAB>type<TAB>message`.

Dependency-free, local-file backed, and generic: it carries no fleet-specific
identity or bridge configuration. Message fields are escaped on write and
unescaped on read.

## Usage

```python
from bus_client import append_row, tail, search, status

append_row("log.tsv", "agent-a", "all", "STATUS", "hello")
tail("log.tsv", 10)
search("log.tsv", "hello")
status("log.tsv")
```

## Record format

Each append writes one UTF-8 line with five tab-separated fields. The
timestamp, sender, recipient and type must be free of tabs, carriage returns
and line feeds. If one contains a separator, `append_row` raises `ValueError`
before creating directories or opening the log.

Messages may contain tabs, line breaks, quotes and literal backslashes.
Use `read_rows` to recover the original text. The writer escapes backslashes,
tabs, carriage returns and line feeds, then applies CSV-style double quoting
to fields containing a double quote.

## Security

Choose a log directory with appropriate read and write permissions. Anyone
with write access can edit the file or supply a sender name. The client
does not authenticate senders or enforce append-only storage. Keep secrets
out of logs.

Use [private vulnerability reporting](https://github.com/hummbl-io/bus-client/security/advisories/new)
or the [HUMMBL security contact](https://github.com/hummbl-io/.github/blob/main/SECURITY.md).
Use synthetic examples and omit real log entries.

## License

MIT.
