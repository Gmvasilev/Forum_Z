# FastAPI Project (Forum Z)

## Overview

Forum Z is a place for gamers to talk. You can start a discussion, ask for help with a problem, reply to others and mark the answer that helped you most.

## Features

- Create an account and log in.
- Start topics in General Discussion or Issues, and search or sort them.
- Reply to topics, like or dislike replies and choose the best one.
- Keep a topic private and invite only the people you want.
- Manage your profile or deactivate your account.
- See the top 10 users.
- Admins can lock and delete topics, remove replies, block users and change roles.

## Technologies Used

- Python and FastAPI
- MariaDB for the database
- HTML, CSS and JavaScript for the web pages

## Installation

You will need [Python 3.14](https://www.python.org/downloads/), [MariaDB](https://mariadb.org/download/) and [Git](https://git-scm.com/downloads).

Follow these steps to set up and run the application:

1. **Download the project**

   ```bash
   # Clone the repository and navigate to the project directory:Face
   git clone https://github.com/Gmvasilev/Forum_Z
   cd Forum_Z
   ```

2. **Install what the project needs**

   ```bash
   # (Recommended) Create and activate a virtual environment:
   # Creation
   python -m venv .venv

    #Activation

   # Windows (Command Prompt):
   .venv\Scripts\activate

   # macOS / Linux
   source .venv/bin/activate

   pip install -r requirements.txt

   ```

3. **Set up the database**

   Open a database tool such as HeidiSQL and run these two files in order:

   1. `build_sql/db_build_script.sql` (creates the database)
   2. `build_sql/pdb_seed_script.sql` (adds sample data)

   To try the app, log in as `bigboss` (an admin) with the password `password`.

4. **Add your settings**

   Make a copy of the example settings file:

   ```bash
   # Windows
   copy .env.example .env

   # macOS / Linux
   cp .env.example .env
   ```

   Open `.env` and fill in your database username and password. Set `DB_NAME` to `forum_z_db`, and change `SECRET_KEY` to any long random text.

5. **Start the app**

   ```bash
   cd app
   python main.py
   ```

   Then open http://127.0.0.1:8000 in your browser. Developers can explore the API at http://127.0.0.1:8000/docs.

## Showcase

The pictures below are design mockups with sample data.

#### Login Page

![Login page](docs/frontend/mockups/01-login.png)

#### Register Page

![Register page](docs/frontend/mockups/02-register.png)

#### Home Page (logged in)

![Home page](docs/frontend/mockups/03-home.png)

## Database Diagram

![Database diagram](build_sql/DB_schema_diagram.png)

## Contributors

For further information, please feel free to contact us.

| Authors | Emails | GitHub |
| ------ | ------ | ------ |
| Georgi Vasilev | gm.vasilev02@gmail.com | [Gmvasilev](https://github.com/Gmvasilev) |
| Pavel Shahov | pavel.k.shahov@gmail.com | [usrname](link) |
| Tsvetelin Istatkov | c.istatkov@gmail.com | [ITsvqt](https://github.com/ITsvqt) |
