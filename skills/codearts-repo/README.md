# CodeArts Repo Skill

Manage CodeArts Repo repositories.

## Tools

### create_repository

Create a new repository in a CodeArts project.

```bash
python tools/create_repository.py \
  --project-name "my-project" \
  --repo-name "my-repo" \
  --description "My repository" \
  --visibility private \
  --region cn-north-4
```

### get_repository_status

Check repository creation status.

```bash
python tools/get_repository_status.py \
  --repository-uuid "d161fd00d9194816a455cb3c1d6a783e" \
  --region cn-north-4
```

### get_repo_id

Get repository ID by project name and repository name.

```bash
python tools/get_repo_id.py \
  --project-name "my-project" \
  --repository-name "my-repo" \
  --region cn-north-4
```

### get_repo_clone_url

Get repository clone URL by project name and repository name.

```bash
python tools/get_repo_clone_url.py \
  --project-name "my-project" \
  --repository-name "my-repo" \
  --region cn-north-4
```

## Authentication

Create a `.credentials` file in your project root:

```ini
HWCLOUD_ACCESS_KEY=your-access-key
HWCLOUD_SECRET_KEY=your-secret-key
HWCLOUD_REGION=cn-north-4
```
