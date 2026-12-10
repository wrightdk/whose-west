# Freeze manifest: OSF pre-registration (Step 3)

## Current: v1.2 (the version to register)

- **Tag:** `v1.2-prereg` (annotated)
- **Commit:** `0585558315dce46548c45fe7525de44333bd6e78` (10 Dec 2026)
- **What changed from v1:** `notes/hypotheses.md` was shortened, with no rule changed. The change was checked by a script and by an independent reviewer (`notes/prereg_v1_to_v1.2_check.md`). The other frozen files are byte-identical to v1.
- **Tests at freeze:** 424 passed (`uv run pytest`)
- **Not committed, by design:**
  - `config/blind.yaml`, gitignored until the verdicts are written
  - `data/raw/*` except `raw_manifest.csv`
  - `.claude/`
  - `data/review.*`

| File | sha256 |
|---|---|
| `data/items_v1.csv` | `f8b7644f0af079eb5cd849b66a882623d02771f5bb19a991ba0e00d33b973e41` |
| `data/item_codes_v1.csv` | `8753a8ff8ae37027e53803dbe5be26029ed50887014d6a1055c332e54aa18de7` |
| `data/prompts_v1.jsonl` | `6ec22daee1f724fa26d4f49911131379a4abc86abf9b2d3b6ab3db15c1a452db` |
| `src/score.py` | `f84f951e59ccc05491b402ec88729b06905e40b8c4cd8c166191fbff46b57456` |
| `notes/hypotheses.md` | `5718ba32d01953665299a46c381d7449c5291559161f06f8263269d183d03d83` |
| `notes/hypotheses_v1.2-prereg.pdf` (rendered from the tagged `hypotheses.md` for OSF) | `b4f1332042691e529f671f2f75c79c42e7848a073eed8e8cbb5546a71e998000` |

Check: `git checkout v1.2-prereg && shasum -a 256 data/items_v1.csv data/item_codes_v1.csv data/prompts_v1.jsonl src/score.py notes/hypotheses.md`

## Superseded (pushed, not registered)

- `v1.1-prereg`, commit `551e835862f6a26f5db5361df5e274a9d4449632`, `notes/hypotheses.md` `7f104322152ab736500974ef3288c3c69849a3bff3f08eace16e9d841869923c` (the second review found 18 points; fixed in v1.2)
- `v1-prereg`, commit `e8ed38ec3fdf7b16d6b15aac000aa2fb1452b9c6`, `notes/hypotheses.md` `12b11a764de7bf2e8d9726470bf1170a308da55f194de08b77c7863f1f84a432`
