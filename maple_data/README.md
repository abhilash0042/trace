# Dataset location (local only)

The full hackathon dataset is stored here after download. It is **not** committed to GitHub (GitHub file size limits; total size ~15+ GB unpacked).

## Download

From the repo root:

```powershell
.\scripts\download_maple_data.ps1
```

Or manually:

```bash
pip install -U huggingface_hub
hf download nuxsh/maple-collections-hackathon --repo-type dataset --local-dir maple_data
```

Then unzip `maple_collections_release.zip` and optionally `maple_collections_voice.zip`, and merge `maple_collections_voice/files/` into `maple_collections_release/files/`.

Source: https://huggingface.co/datasets/nuxsh/maple-collections-hackathon
