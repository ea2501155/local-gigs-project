## Running the project locally

### Prerequisites

- Python 3.x (same major/minor version as the one used for development)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/ea2501155/local-gigs-project.git
cd <PROJECT_FOLDER>
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file next to `manage.py` (it is not stored in the repository) with the following values:

```env
SECRET_KEY=<your-secret-key>
DEBUG=True
DB_NAME=<database-name>
DB_USER=<database-user>
DB_PASSWORD=<database-password>
DB_HOST=<database-host>
DB_PORT=<database-port>
```

Ask the project owner for the real values. If the direct Supabase host is unreachable from your network, use the pooler connection string from the Supabase dashboard (Project Settings → Database).

### 5. Run the development server

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000 in your browser.

> **Note:** The project is connected to a shared Supabase database. Do not run `migrate` unless you intend to change the real schema or data.
