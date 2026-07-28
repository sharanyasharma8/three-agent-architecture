# Contributing

Thanks for taking an interest 🙏 This started as an experiment, and the whole point of
open-sourcing it is to see where builders take it. Ideas, critiques, and PRs are all
welcome — including "here's why this approach is wrong."

## Ways to contribute

- **Try it and file an issue** — run the [customer-churn example](examples/customer-churn/)
  and tell us what broke, what confused you, or what you'd expect instead.
- **Add a domain example** — the most valuable contribution. Copy `examples/customer-churn/`
  and adapt it to fraud, credit risk, healthcare, security alerts, etc. (synthetic data only).
- **Improve the templates** — flesh out the code skeletons in [`templates/`](templates/).
- **Build the UI** — a way to watch the hand-offs, diff iterations, and approve feedback in
  one place (see the issues).
- **Docs** — clarify the prompts, the contracts, or the iteration convention.

Browse the [`good first issue`](https://github.com/smandalika/three-agent-architecture/labels/good%20first%20issue)
label for approachable starting points.

## Dev setup

Requires Python 3.10+.

```bash
git clone https://github.com/smandalika/three-agent-architecture
cd three-agent-architecture/examples/customer-churn
pip install -r requirements.txt
python generate_data.py && python run_demo.py
```

Read `README.md` → `ARCHITECTURE.md` → `COMMUNICATION.md` → `ITERATIONS.md` for how the
pieces fit.

## Ground rules (important for this project)

1. **No real data, PII, secrets, or API keys — ever.** Examples must use **synthetic or
   public** data. This repo was deliberately built clean-room; keep it that way.
2. **Honor the contracts.** New agents/examples should read and write the file schemas in
   [`contracts/`](contracts/) so pieces stay interchangeable.
3. **Keep signals interpretable.** A candidate should always decompose into human-readable
   reasons — don't add an opaque model as a "signal" without an explanation path.
4. **Examples must be runnable end-to-end** on a fresh clone with only their `requirements.txt`.

## Submitting a change

1. Fork the repo and create a branch (`git checkout -b my-example`).
2. Make your change; run the churn example to confirm nothing broke.
3. Open a pull request describing **what** and **why**. Small, focused PRs merge fastest.
4. Link the issue it addresses, if any.

## Conduct

Be kind and assume good faith. This is a learning-in-public project — questions are welcome,
gatekeeping is not.

## License

By contributing, you agree your contributions are licensed under the repo's
[Apache-2.0](LICENSE) license.
