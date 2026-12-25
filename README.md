# MIS Project

The starter site lives in public/. Everything there will be public after deployment.
Preview with `python3 -m http.server 8000 --bind 127.0.0.1 --directory public`.

## First publication

Run from this directory in a network-connected terminal. Verify the active account before creating the private repository.

```sh
gh auth status || gh auth login
gh auth setup-git
gh repo create mis-project --private --source=. --remote=origin --push
```

In the [Render dashboard](https://dashboard.render.com/), choose New → Blueprint,
connect the GitHub repository and review render.yaml before applying.
Check the first deployment and open the assigned URL. Later main pushes
trigger deployment after GitHub Actions checks pass.

## Each change

```sh
git add public/index.html
git diff --cached
./scripts/update "feat: add project overview"
git log --oneline -10
```

Stage only the files you intend to share. The helper checks the working tree,
commits staged files and pushes the current branch including earlier local commits.
Run it without arguments to retry a push with nothing staged.
For review, create a branch with `git switch -c feature/overview` before editing,
then open a pull request after pushing. Merge into main to deploy.
To undo a published change, use `git revert COMMIT_ID` and push the new commit.
