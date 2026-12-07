# Publish an edition

Each edition has a permanent directory name, a TEI source file and a short configuration file. A push to `main` rebuilds the whole catalogue, checks the outputs, and sends the verified website to GitHub Pages. The repository can stay on GitHub Free as a public project. The **View deployment** link on the latest successful run gives the site's live address.

## Prepare a title

Start in the repository root. Use Python 3.12 and install the project's dependencies in a virtual environment.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
git switch -c edition/parish-library
python editions.py init parish-library --title "The Parish Library" --template wls-modern
```

Edit `editions/parish-library/source.xml`. Supply the title, responsibility statement, publication information, rights and language in the TEI header, then add the text and its divisions. Set the description, genre and template in `editions/parish-library/edition.toml`. The slug `parish-library` becomes part of the public address. Keep it stable so citations and bookmarks continue to work.

For a critical edition, add the witness list and readings to the TEI, then place the facsimile image files inside the edition directory. Use the same relative paths in the graphics and commit those files with the source. The build generates the portable Markdown and TEI packages. [Encoding a critical edition](critical-editions.md) · [Complete example](../editions/the-library-key/)

The new edition starts with `publish = false`. Preview it alongside published titles with the following commands.

```sh
python editions.py check
python editions.py build --include-drafts
python editions.py verify --include-drafts
python editions.py serve
```

Open [the local catalogue](http://127.0.0.1:8000/) and follow the new title. Read the HTML on a narrow screen and tab through navigation and notes. Open the standalone HTML, Word document, print PDF, Markdown and EPUB. Check representative quotations, notes, Greek and Hebrew, chapter breaks and links against the TEI. A draft flag controls catalogue publication. Source committed to a public repository is publicly readable, including source on branches. Work on a private local copy while a text is under embargo.

## Publish the reviewed edition

Change `publish = true` in the edition's configuration. From the repository root, stop the preview server with Ctrl+C and run a release build.

```sh
python editions.py check
python editions.py build
python editions.py verify
git add editions/parish-library
git commit -m "Publish The Parish Library"
git push -u origin edition/parish-library
```

Open a pull request into `main`. **Build and verify the catalogue** runs the same release build, checks the EPUB packages with W3C EPUBCheck, and attaches the generated website as the `github-pages` artifact. To review the CI copy, download the artifact, unzip it, and extract the enclosed `artifact.tar` into a new directory. Serve that directory with Python's HTTP server. A pull request has no public preview URL by default.

Merge when the build succeeds. On `main`, the workflow reruns the checks and deploys the verified artifact. Open **Actions → Build and publish editions → Publish to GitHub Pages → View deployment**. Follow the catalogue entry and open its downloads from the live URL. A later correction uses the same edit, review and merge process.

## Host configuration

For a new GitHub Pages instance, open **Settings → Pages → Build and deployment** and select **GitHub Actions** as the source. A repository administrator with an authenticated GitHub CLI can enable a new instance from its working tree.

```sh
gh api --method POST 'repos/{owner}/{repo}/pages' -f build_type=workflow
```

For an existing instance, use `--method PUT` with the same arguments. Run the publishing workflow from `main` if it was already pushed before Pages was enabled. The standard project address follows `https://OWNER.github.io/REPOSITORY/`. An account with a custom Pages domain can have another address. The service limit is 1 GB for the published site and the soft bandwidth limit is 100 GB per month. For a large facsimile collection, publish the text and downloads here and link to the institution's image service. [GitHub setup](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) · [Hosting limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)

### Alternative for a branch-based Pages site

When a host administrator uses branch publishing, keep generated files on a dedicated `site-output` branch under `/docs`. The `docs/` on `main` contains project documentation. Configure the repository Actions variable `PAGES_BRANCH_PUBLISHING` to `true` to skip the workflow deployment job. CI will still build and verify edits. If Actions is unavailable, run the same checks locally.

Create a disposable publishing checkout once. These commands assume the checkout is outside the source repository.

```sh
git clone --no-checkout "$(git remote get-url origin)" ../editions-published
git -C ../editions-published switch --orphan site-output
```

For an existing `site-output` branch, clone it with `git clone --branch site-output "$(git remote get-url origin)" ../editions-published` instead. From the source checkout on the reviewed `main` revision, repeat this sequence for each release. The `rsync` destination is exclusively for generated site files.

```sh
python editions.py check
python editions.py build
python editions.py verify
mkdir -p ../editions-published/docs
rsync -a --delete _site/ ../editions-published/docs/
touch ../editions-published/docs/.nojekyll
git -C ../editions-published add -A docs
git -C ../editions-published commit -m "Publish site from $(git rev-parse --short HEAD)"
git -C ../editions-published push -u origin site-output
```

In **Settings → Pages**, choose **Deploy from a branch**, select **site-output /docs**, and save. For subsequent releases, first pull this checkout with `git -C ../editions-published pull --ff-only`. GitHub still runs its built-in Pages deployment for branch publishing. The verified `_site/` directory can also be uploaded unchanged to an ordinary static host. [GitHub branch publishing](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

## Diagnose and roll back

| Symptom | What to check |
| --- | --- |
| A title is missing | Confirm the correct source branch was merged, `publish = true` is set, and the latest deployment includes that commit. |
| A build fails | Open the first failing step in **Actions**, correct the indicated source, asset or template, and rerun the three release commands. EPUBCheck reports the packaged filename and location of a validation error. |
| The site returns 404 | Check the exact **View deployment** URL, the configured Pages publishing source, and that `index.html` is at the top of the uploaded website. |
| Only nested pages or downloads return 404 | Compare the actual generated paths and link case. Test under the project subpath, including links followed directly from a fresh browser tab. |
| A font or script looks wrong | Install suitable local fonts and regenerate the PDF. Compare the output with the Actions PDF built with the project's fonts and Noto/DejaVu fallbacks. |
| Deployment is denied | Confirm Pages uses **GitHub Actions**, the `github-pages` environment permits `main`, and the deployment job has `pages: write` and `id-token: write`. |

A failed build stops before deployment, so the previous site remains available. To roll back a published change, revert its source commit on a branch from current `main`, review the rebuilt site, and merge. For a squash-merged edition, use `git revert <commit>`. For a merge commit, use `git revert -m 1 <merge-commit>`. If several later editions have appeared, revert just the faulty title's change to preserve them. A branch-published site can similarly revert its output commit and push the restoration, then correct the source before the following release.
