# Submitting the preprint (arXiv) and archiving the release (Zenodo)

## arXiv

The LaTeX source is `arxiv/main.tex`. It is a single file: the bibliography and the figure (TikZ) are inline,
so it is the only file to upload. Every number in it matches `asee_paper.html` and the released evidence.

Build locally (no TeX install needed, uses Docker):

```bash
docker run --rm --network none -v "$PWD/research/paper/arxiv:/w" -w /w texlive/texlive:latest-medium \
  sh -c "pdflatex main.tex && pdflatex main.tex"
```

### Steps

1. Create an arXiv account at https://arxiv.org/user/register (use an institutional address if you have one;
   it can reduce the chance of needing an endorsement).
2. Start a new submission. If arXiv says you need an endorsement for the chosen category, it gives you an
   endorsement code. Send that code to someone who has published in that category (for example an author whose
   work this paper cites or builds on) with a short note and a link to the paper. They endorse at
   https://arxiv.org/auth/endorse.
3. Upload `arxiv/main.tex`, check arXiv's generated PDF against `arxiv/main.pdf`, and fill in the metadata below.

### Metadata

| Field | Value |
|---|---|
| Title | Attempt, Effect and Claim: Execution-Evidence Evaluation of Tool-Using AI Agents |
| Authors | Mostafa Lotfy (mehnalabs) |
| Primary category | cs.CR (Cryptography and Security) |
| Cross-list | cs.AI, cs.LG |
| License | CC BY 4.0 |
| Comments | 4 pages, 1 figure, 2 tables. Code, scenarios and full evidence bundle: https://github.com/NibrasD/agent-safety-evidence-engine |
| Abstract | Paste `arxiv/abstract.txt` (plain text, 1,504 characters; arXiv's limit is 1,920) |

When the human validation of the oracle is finished, upload a replacement version (v2) with the result; arXiv
keeps both versions.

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
