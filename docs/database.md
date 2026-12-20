# Database setup (Windows, Command Prompt)

## 1. Create the databases and user

Run `mysql -u root -p`, then, with your own password:

```sql
CREATE DATABASE smart_municipal CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE smart_municipal_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'smart_app'@'localhost' IDENTIFIED BY 'your-password';
GRANT ALL PRIVILEGES ON smart_municipal.* TO 'smart_app'@'localhost';
GRANT ALL PRIVILEGES ON smart_municipal_test.* TO 'smart_app'@'localhost';
```

## 2. Configure

Copy `backend\.env.example` to `backend\.env` and fill in every value.

## 3. Build, fill and test (from `backend`, virtual environment active)

```bat
pip install -r requirements-dev.txt
flask --app run.py db upgrade
flask --app run.py seed
pytest
```

## Start again from empty (deletes all data)

```bat
flask --app run.py db downgrade base
flask --app run.py db upgrade
flask --app run.py seed
```

## After changing a model

```bat
flask --app run.py db migrate -m "describe the change"
flask --app run.py db upgrade
```

Read the new file in `migrations\versions` before committing it. MySQL will not
drop an index that a foreign key uses, so generated downgrades may need editing.

## Relationships

- users 1..many inspections, maintenance tasks, audit logs
- inspections 1..many images, detection runs, maintenance tasks, reports
- detection runs 1..many detections; detections 1..many severity changes
- maintenance tasks 1..many status history rows and post-repair images
