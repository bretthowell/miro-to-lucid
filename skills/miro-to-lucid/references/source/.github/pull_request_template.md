## Summary

Describe the change and why it is needed.

## Type

- [ ] Bug fix
- [ ] Fidelity improvement
- [ ] UI/UX change
- [ ] API/architecture change
- [ ] Documentation
- [ ] Packaging/release
- [ ] Security/risk disposition

## Local Validation

- [ ] `pytest`
- [ ] `node --check web/static/app.js`
- [ ] `python3 -m py_compile scripts/build_skill_zip.py`
- [ ] `make package-skill` if packaging or skill files changed

## Safety Checklist

- [ ] No `.env`, tokens, client secrets, run archives, generated `.lucid` files, logs, PIDs, or customer data are included.
- [ ] Local replay/generation remains local-only.
- [ ] Remote Miro/Lucid calls are explicit and documented.
- [ ] Any provider terms, credential, retention, or security implications are documented.

## Fidelity Notes

If this changes generated output, summarize affected classes:

- Content:
- Color:
- Shape:
- Size:
- Position:
- Connectors:
- Unsupported fallback:
- Payload/chunking:

## Screenshots Or Reports

Attach only sanitized screenshots or reports. Do not attach private board data.
