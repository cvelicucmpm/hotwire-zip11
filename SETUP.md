# Setup: zip11

How to set up a computer to work on this project. **Part 1** is the same in every Hotwire repo.
**Part 2** is specific to zip11.

## Part 1: Set up your machine (all Hotwire projects)

### 1. Install the tools

These steps are for macOS. Install Homebrew from <https://brew.sh>, then:

```bash
brew install git gh python node
```

- **Python:** use Homebrew's Python (3.11 or newer). The `python3` that comes with macOS is 3.9, which is
  too old for some projects. Check with `which python3`: it should print `/opt/homebrew/bin/python3`.
  If it doesn't, run `echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile` and open a new terminal.
- **Node** is only needed by some of the other Hotwire projects.

### 2. Tell git who you are

Every commit records a name and email. Use the email Hotwire knows you by.

On a machine or VM used **only for Hotwire**:

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

On a machine **shared with other clients**, set the Hotwire identity for the Hotwire folder only:

```bash
git config --global includeIf."gitdir:~/projects/hotwire-communications/".path ~/.gitconfig-hotwire
git config --file ~/.gitconfig-hotwire user.name "Your Name"
git config --file ~/.gitconfig-hotwire user.email "you@example.com"
```

Inside any repo, `git config user.email` shows which email will be used.

### 3. Get access to GitHub

This repo is public. The other Hotwire repos are private: ask the owner to add you as a collaborator.
Their own SETUP.md lists them.

- **Collaborators:** sign in with `gh auth login` → GitHub.com → HTTPS → Yes → Login with a web browser.
  (Fine-grained tokens can't reach another person's personal repos, so use the browser sign-in.)
- **Repo owner, or once the repos are in a Hotwire organization:** you can limit a machine to just the Hotwire repos with a
  fine-grained token:
  1. Go to <https://github.com/settings/personal-access-tokens/new>
  2. Name it after the machine (for example "Hotwire VM") and set an expiry
  3. **Resource owner:** the account or organization that owns the repos
  4. **Repository access:** Only select repositories, then tick the `hotwire-*` repos
  5. **Permissions → Contents:** Read and write
  6. Generate it and copy it (GitHub shows it only once). Then run `gh auth login` → GitHub.com → HTTPS → Yes →
     **Paste an authentication token**

  When a new repo is added, edit the token and tick it. Never paste a token into a chat, a file or a commit.

### 4. Clone the projects

Keep the repos in a normal folder, **not** in OneDrive, iCloud or Dropbox, because syncing can corrupt git's files.

```bash
mkdir -p ~/projects/hotwire-communications && cd ~/projects/hotwire-communications
gh repo clone cvelicucmpm/hotwire-zip11 zip11
```

The other projects are cloned the same way. The SETUP.md in any of the private repos has a script (`sync-all.sh`) that clones them all and keeps them up to date.

### 5. The everyday routine

```bash
git pull                          # start of a session: get changes made elsewhere
# ...work...
git status                        # check what changed, and that no secrets or client data are listed
git add <files>
git commit -m "Say what changed"
git push                          # send it to GitHub
```

### 6. Never commit

Secrets (tokens, API keys, passwords, `.env`, config files with real tokens, `users.json`, certificates
and keys) and client data. Each repo's `.gitignore` covers the files it knows about. Still, check
`git status` before every commit.

## Part 2: Set up zip11

**What it is:** a command-line tool that reads a CSV of US street addresses, looks each one up with
the USPS Addresses v3 API, and writes a CSV with the ZIP+4 and the 11-digit delivery-point ZIP.

**You need** Python 3 and the `requests` package, plus `reportlab` if you rebuild the PDF guide.
You also need USPS API credentials, which are free at <https://developers.usps.com/getting-started>.

```bash
cd ~/projects/hotwire-communications/zip11
python3 -m venv .venv
.venv/bin/pip install requests            # add reportlab to rebuild the user guide PDF

export USPS_CLIENT_ID=...                 # your USPS credentials - never put them in a file
export USPS_CLIENT_SECRET=...

.venv/bin/python zip11.py --test sample_input.csv out.csv   # USPS test environment first
.venv/bin/python zip11.py sample_input.csv out.csv          # production
.venv/bin/python make_pdf.py                                # rebuild ZIP11_User_Guide.pdf
```

**Things to know:**
- USPS allows **60 requests an hour** by default. Keep each run to 60 addresses or fewer, and run it at most
  once an hour, or you'll get HTTP 429 errors. The delay between requests is `RATE_LIMIT_DELAY` in `zip11.py`.
- Input columns are recognized by name, ignoring case (`street`, `apt`, `st`, `zipcode` and so on).
- **This repo is public.** Never commit credentials or real customer addresses. `sample_input.csv`
  holds well-known public addresses only.
- If you change options or output columns, update `make_pdf.py` and rebuild the PDF.
