# SLURP2 command reference

Structured list for operators and agents. Machine-readable source: [`commands.json`](commands.json).

| Command | Description |
|---------|-------------|
| `ssh -F config/remote-ssh/slurp2-aws.conf -o ServerAliveInterval=30 -o IPQoS=none slurp2-aws` | Connect: open a terminal session to the AWS SLURP2 server via SSH. |

## connect-aws-slurp2

**Command (macOS / Linux / PowerShell from repo root):**

```bash
cd /Users/p/src/SLURP-ERP   # or your clone path
ssh -F config/remote-ssh/slurp2-aws.conf -o ServerAliveInterval=30 -o IPQoS=none slurp2-aws
```

**If you see `client_loop: send disconnect: Broken pipe` right after login:** use the command above (not bare `ssh -i qb-trace-keys.pem` from `~`), keep the terminal focused, and avoid closing the panel. On Mac, `IPQoS none` in `slurp2-aws.conf` fixes many Wi‑Fi/Cursor drops. Test with `ssh -v -F config/remote-ssh/slurp2-aws.conf slurp2-aws` to see who closes the session.

**Description:** Connect: open a terminal session to the AWS SLURP2 server via SSH.

**Long description:** Connect: Open a Cursor terminal (or system terminal) and attach an interactive shell to the AWS SLURP2 EC2 host. Use the SSH host alias and settings from `config/remote-ssh/slurp2-aws.conf` (copy from `config/remote-ssh/slurp2-aws.conf.example` if you do not have the local file yet; `slurp2-aws.conf` is gitignored). Run from the repository root. On macOS or Linux, use Terminal or the Cursor integrated terminal. On Windows, use PowerShell from the repo root with the same command. In Cursor you can also use **Remote-SSH: Connect to Host…** → `slurp2-aws` after pointing `remote.SSH.configFile` at the absolute path of `slurp2-aws.conf`. On the server, code lives at `/home/ubuntu/src/SLURP2`; the test app is `http://<public-ip>:18080/` (plain HTTP).
