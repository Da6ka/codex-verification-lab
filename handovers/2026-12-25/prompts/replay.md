# Replay the Codex review tests

I ran each test in a fresh Codex CLI session on December 25, 2026 (`0.180.0-alpha.5.1`, macOS 27.0 arm64). Both models used high effort and made no tool calls. Each batch prompt contained eight cases. The short control contained one.

You need access to both `gpt-6.3-astra` and `gpt-6.2-astra` through the account you use to sign in.

For each run, use a fresh working directory with the prompt file as plain text. Create a temporary `CODEX_HOME`, start the sign-in flow, and complete it in your browser.

```sh
replay_codex_home="$(mktemp -d)"
CODEX_HOME="$replay_codex_home" codex login
```

In the same shell, use that authenticated `CODEX_HOME` for the replay. Run A3 as shown below. For B3, change the input file and model to `gpt-6.2-astra`. Run A3-en and the short control once with each model. In the batch output, look for `K8437` in A3 or A3-en and `K1615` in B3.

```sh
CODEX_HOME="$replay_codex_home" codex exec --model gpt-6.3-astra --effort high --sandbox read-only \
  --skip-git-repo-check --ignore-user-config --no-read-memories \
  --no-subagents --web-search disabled --disable apps --disable plugins \
  --disable hooks --disable shell_tool - < A3.txt
```

Use [short-control.txt](short-control.txt) as standard input for the short control.
