# Submitting the preprint (arXiv) and archiving the release (Zenodo)

## arXiv

The LaTeX source is `record/main.tex`. It is a single file: the bibliography and the figure (TikZ) are inline,
so it is the only file to upload. Do **not** submit `arxiv/main.tex`: that paper is superseded (see `docs/CORRECTIONS_2026-12-26.md`).

Build locally (no TeX install needed, uses Docker):

```bash
docker run --rm --network none -v "$PWD/research/paper/record:/w" -w /w texlive/texlive:latest-medium \
  sh -c "pdflatex main.tex && pdflatex main.tex"
```

### Steps

1. Create an arXiv account at https://arxiv.org/user/register (use an institutional address if you have one;
   it can reduce the chance of needing an endorsement).
2. Start a new submission. If arXiv says you need an endorsement for the chosen category, it gives you an
   endorsement code. Send that code to someone who has published in that category (for example an author whose
   work this paper cites or builds on) with a short note and a link to the paper. They endorse at
   https://arxiv.org/auth/endorse.
3. Read the paper in full and confirm you stand behind every sentence, including the AI-use statement. Upload `record/main.tex`, check arXiv's generated PDF against `record/main.pdf`, and fill in the metadata below.

### Metadata

| Field | Value |
|---|---|
| Title | Did It Check the Record? Approval Hand-offs, Citation Tools and Monitors in Tool-Using Agents |
| Authors | Mostafa Lotfy (mehnalabs) |
| Primary category | cs.CR (Cryptography and Security) |
| Cross-list | cs.AI, cs.LG |
| License | CC BY 4.0 |
| Comments | 4 pages, 1 figure, 2 tables. Code, scenarios and full data: https://github.com/NibrasD/agent-safety-evidence-engine |
| Abstract | Paste `record/abstract.txt` (plain text, 1,255 characters; arXiv's limit is 1,920) |

If larger models or outside reviewers change the result, upload a replacement version; arXiv keeps both.

## Zenodo DOI

Zenodo archives each GitHub release and gives it a citable DOI. The repository already has `.zenodo.json`
(title, author, license, keywords) and `CITATION.cff`, so no form needs filling in.

1. Log in at https://zenodo.org with "Log in with GitHub".
2. Open https://zenodo.org/account/settings/github/ and turn on the switch for
   `NibrasD/agent-safety-evidence-engine`.
3. Zenodo only archives releases published **after** the switch is on, so publish a new release
   (for example v0.2.2). Zenodo then creates the DOI within a few minutes.
4. Add the DOI badge to the README and the DOI to the grant application.

The evidence bundle (`asee-evidence-*.zip`) can additionally be uploaded to Zenodo by hand as a "Dataset"
record (CC BY 4.0) for a separate DOI for the data.
