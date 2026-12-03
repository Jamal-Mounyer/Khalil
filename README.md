
# Khalil – Community & Learning Platform for New Muslims

Khalil is a community and learning platform designed to support new Muslims throughout their learning journey. It provides access to structured Islamic learning resources, supportive communities, and interactive features that help users learn, connect, and grow together.

The platform combines educational content, real-time communication, and AI-assisted guidance into one accessible environment.

## 🏆 Achievement

**3rd Place – ASU Expo FITers 26**

- Track: Intelligence Frontier
- Competition: 27 participating teams

## ✨ Key Features

### 📚 Learning Paths
- Structured learning paths to help new Muslims explore Islamic teachings.
- Organized educational content to support continuous learning.
- Access to learning resources without requiring an account.

### 👥 Community & Groups
- Community groups where users can connect and interact.
- Real-time messaging to encourage discussions and knowledge sharing.
- Notifications to keep users updated on community activities.

### 🤖 AI-Assisted Guidance
- AI-powered assistance to help users find answers to their questions.
- Retrieval-Augmented Generation (RAG) to provide context from curated Islamic sources.
- Designed to make accessing relevant Islamic knowledge easier.

### 🕌 Additional Features
- Islamic calendar integration.
- YouTube learning resources for guest users.

## 🛠️ Tech Stack

| Area | Technologies |
|---|---|
| Backend | Python, Django, Django REST Framework |
| Real-time Communication | Django Channels, WebSockets |
| Database | PostgreSQL |
| Authentication | JWT, Simple JWT |
| Frontend | Angular |
| AI Integration | Retrieval-Augmented Generation (RAG) |

## 🏗️ Architecture

Khalil consists of three main components:

- **Frontend:** Angular application responsible for the user interface and interaction.
- **Backend:** Django REST Framework responsible for business logic, APIs, authentication, authorization, and data management.
- **AI Component:** RAG-based system that retrieves relevant information from curated Islamic sources to support AI-assisted responses.

The backend also uses Django Channels to support real-time communication through WebSockets.

### High-Level Architecture

```mermaid
flowchart TD
    A[Angular Frontend] -->|REST API| B[Django REST Framework]
    A <-->|WebSockets| C[Django Channels]
    B --> D[(PostgreSQL)]
    C --> D
    B --> E[AI / RAG Component]
    E --> F[Curated Islamic Sources]
```

## 🚀 Getting Started

Follow the instructions below to set up and run the different components of Khalil.

### Prerequisites

Make sure you have the following installed:

- Python 3.12
- Pipenv
- Node.js and npm
- PostgreSQL

### 1. Backend Setup (Django)

The backend dependencies are managed using Pipenv.

From the backend folder, install the dependencies:

```bash
cd backend/
pipenv install
```

**Configure Environment Variables**

Create your `.env` file:

```bash
cp .env.example .env
```

Configure the required environment variables according to the Django settings, including your Django secret key and database connection details.

Make sure your PostgreSQL database is created and its credentials match your configuration.


**Apply the database migrations:**

```bash
pipenv run python manage.py migrate
```

Start the Django development server:

```bash
pipenv run python manage.py runserver
```

The backend will be available at `http://127.0.0.1:8000/`.

### 2. Frontend Setup (Angular)

Navigate to the frontend directory:

```bash
cd frontEnd/
```

Install the dependencies:

```bash
npm install
```

Start the Angular development server:

```bash
npm start
```

The frontend will be available at `http://localhost:4200/`.

### 3. RAG Model Setup

The RAG model is maintained as a separate component with its own dependencies and configuration.

For detailed installation, configuration, and startup instructions, refer to the [RAG Model README](RAG%20model/README.md) inside the `RAG model` directory.

## 📂 Project Structure

```text
Khalil/
│
├── backend/          # Django backend
│   │
│   ├── Pipfile         # Python dependencies
│   └── Pipfile.lock    # Locked dependency versions
│
├── frontEnd/         # Angular frontend
│
├── RAG model/          # AI / RAG component
├── LICENSE
└── README.md
```


## 🎯 Project Goals

Khalil aims to make the transition into learning about Islam more accessible by providing:

- A structured learning experience.
- A welcoming environment for community interaction.
- Accessible educational resources.
- AI-assisted guidance supported by curated knowledge sources.

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for more information.

---

<p align="center">
  Built with dedication to support learning, knowledge, and community.
</p>
