Great. Let's start WorkSphere properly. Before writing any code, we'll design the architecture and database so that we don't have to make major structural changes later.

We'll complete two tasks:

1. **Task 0.1 – Application Architecture**
2. **Task 0.2 – Database Design and ER Diagram**

I'll explain the decisions behind the architecture because I want you to understand why we're designing it this way.

# Task 0.1 – Application Architecture

## 1. Understanding the application

WorkSphere will be a multi-user project management application.

The application will support multiple organizations, and each organization can have multiple teams and projects.

Let's understand it with an example.

Imagine Alien House Networks is using WorkSphere.

It has three teams:

- Development Team
- Marketing Team
- Design Team

The development team is working on two projects:

- Company Website
- Customer Management System

Each project contains multiple tasks.

For example:

**Project: Company Website**

| Task | Assigned To | Status |
|---|---|---|
| Create Homepage | Ritesh | Completed |
| Develop Login API | Rahul | In Progress |
| Develop Registration API | Ritesh | To Do |
| Database Integration | Aman | In Review |

A project manager can create tasks, assign them to team members and monitor progress.

Employees can view their assigned tasks, update their progress and collaborate through comments.

This is the central workflow of WorkSphere.

## 2. Application hierarchy

Our application will follow this hierarchy:

```text
WorkSphere
│
└── Organization
     │
     ├── Members
     │
     ├── Teams
     │    │
     │    ├── Development Team
     │    ├── Marketing Team
     │    └── Design Team
     │
     └── Projects
          │
          ├── Project 1
          │    │
          │    ├── Task 1
          │    ├── Task 2
          │    └── Task 3
          │
          └── Project 2
               │
               ├── Task 1
               └── Task 2
```

There is one important distinction:

An organization can have multiple teams, but a project can be assigned to one primary team.

A project will also have its own members. Being part of a team will not automatically grant access to every project associated with that team.

This gives us more control over project permissions.

---

## 3. Architecture pattern

We'll use a **Modular Monolithic Architecture**.

What does this mean?

Instead of building multiple independent services, we'll develop one Django application and divide it into separate Django apps.

For example:

- Accounts handles users and authentication.
- Organizations handles organization management.
- Teams handles teams and memberships.
- Projects handles project management.
- Tasks handles task management.

Each app will have its own responsibilities.

### Why not microservices?

For this project, microservices would introduce unnecessary complexity.

We would have to manage:
- Multiple independent services.
- Service-to-service communication.
- Distributed authentication.
- Multiple deployments.
- Distributed transactions.

A modular monolith is easier to develop, test and deploy while still allowing us to maintain clean application boundaries.

### Application architecture diagram

```text
                WORKSPHERE
                    |
          -----------------------
          |                     |
      Web Interface         REST API
          |                     |
     Django Templates    Django REST Framework
          |                     |
          -----------------------
                    |
              Business Logic
                    |
        --------------------------
        |           |            |
     Accounts    Projects      Tasks
        |           |            |
        --------------------------
                    |
                 ORM
                    |
               PostgreSQL
                    |
        --------------------------
        |                        |
      Redis                    Celery
                                 |
                           Background Tasks
```

Django Templates will provide the browser interface.

DRF will expose REST APIs.

Both interfaces should use the same underlying business rules rather than implementing the same logic independently.

This is an important architectural decision.

---

## 4. Django application modules

We'll organize the application into these Django apps.

| Django App | Responsibility |
|---|---|
| accounts | User registration, login, profiles and authentication |
| organizations | Organization creation and membership management |
| teams | Team creation and team membership |
| projects | Project creation, management and membership |
| tasks | Task creation, assignment and workflow |
| collaboration | Comments, attachments and activity logs |
| notifications | In-app notifications and email notifications |
| analytics | Dashboard statistics and reporting |

We'll introduce each app when we reach its development phase.

We won't create unnecessary apps just for the sake of having a large project structure.

---

# Task 0.2 – Database Architecture

Now comes the most important part.

We'll design the database before creating Django models.

## 1. Identify the database entities

Based on our requirements, we need the following entities.

| No. | Entity | Purpose |
|---|---|---|
| 1 | User | Stores application users |
| 2 | Organization | Stores organizations |
| 3 | OrganizationMembership | Connects users with organizations |
| 4 | Team | Stores teams |
| 5 | TeamMembership | Connects users with teams |
| 6 | Project | Stores projects |
| 7 | ProjectMembership | Connects users with projects |
| 8 | Task | Stores project tasks |
| 9 | TaskComment | Stores comments on tasks |
| 10 | TaskAttachment | Stores task-related files |
| 11 | ActivityLog | Records important application activities |
| 12 | Notification | Stores notifications for users |

Let's understand their relationships.

## 2. User and Organization

First, we have users.

A user can create multiple organizations.

An organization can have multiple users.

This is a **many-to-many relationship**.

We need an intermediate table called `OrganizationMembership`.

Why?

Because we need to store additional information about the relationship, particularly the user's role.

For example:

| User | Organization | Role |
|---|---|---|
| Ritesh | Alien House | Owner |
| Rahul | Alien House | Admin |
| Aman | Alien House | Member |
| Priya | Alien House | Member |
| Ritesh | Another Company | Admin |

Notice that Ritesh belongs to two organizations but has different roles in each.

This is why we shouldn't store a single organization or role directly inside the User model.

### OrganizationMembership fields

| Field | Type | Purpose |
|---|---|---|
| id | Primary Key | Unique membership ID |
| user_id | Foreign Key | References User |
| organization_id | Foreign Key | References Organization |
| role | Choice Field | OWNER, ADMIN, MEMBER |
| joined_at | DateTime | Membership creation date |

**Constraint:** A user cannot have duplicate memberships in the same organization.

We'll enforce this using a database unique constraint on `(user, organization)`.

We'll also enforce a single organization owner using a conditional unique constraint and ownership-transfer logic.

---

## 3. Organization and Team

One organization can contain multiple teams.

Each team belongs to exactly one organization.

This is a **one-to-many relationship**.

For example:

```text
Organization: Alien House
    |
    |---- Development Team
    |
    |---- Marketing Team
    |
    |---- Design Team
```

### Team model

| Field | Type | Purpose |
|---|---|---|
| id | Primary Key | Team ID |
| organization_id | Foreign Key | References Organization |
| name | CharField | Team name |
| description | TextField | Team description |
| created_by_id | Foreign Key | User who created the team |
| created_at | DateTime | Creation date |
| updated_at | DateTime | Last update |

### TeamMembership

A team can have multiple users, and a user can belong to multiple teams.

Therefore, we need another many-to-many relationship.

We'll create `TeamMembership`.

| Field | Type |
|---|---|
| id | Primary Key |
| team_id | Foreign Key |
| user_id | Foreign Key |
| role | LEAD / MEMBER |
| joined_at | DateTime |

A user can be a team lead in one team and a regular member in another.

We'll validate that team members also belong to the organization that owns the team.

---

## 4. Organization and Project

An organization can have multiple projects.

Each project belongs to exactly one organization.

For our initial version, a project can optionally be associated with one primary team.

Example:

```text
Organization: Alien House
    |
    |---- Project: Company Website
    |        |
    |        └── Team: Development
    |
    |---- Project: SEO Campaign
    |        |
    |        └── Team: Marketing
    |
    |---- Project: Internal CRM
             |
             └── Team: Development
```

### Project model

| Field | Type | Purpose |
|---|---|---|
| id | Primary Key | Project ID |
| organization_id | Foreign Key | References Organization |
| team_id | Foreign Key | References Team (optional) |
| name | CharField | Project name |
| key | CharField | Project identifier |
| description | TextField | Project description |
| status | Choice Field | Planning, Active, On Hold, Completed, Archived |
| start_date | Date | Project start date |
| due_date | Date | Project deadline |
| created_by_id | Foreign Key | Project creator |
| created_at | DateTime | Creation date |
| updated_at | DateTime | Last update |

The project key will be unique within its organization.

For example:

```text
WEB-001
WEB-002
CRM-001
```

The `team_id` can be NULL when a project is not assigned to a particular team.

---

## 5. Project and ProjectMembership

A project can have multiple members.

A user can participate in multiple projects.

This is another many-to-many relationship.

We'll create `ProjectMembership`.

| Field | Type | Purpose |
|---|---|---|
| id | Primary Key | Membership ID |
| project_id | Foreign Key | References Project |
| user_id | Foreign Key | References User |
| role | Choice Field | MANAGER / MEMBER |
| joined_at | DateTime | Membership date |

Why do we need ProjectMembership when we already have TeamMembership?

Because not every team member necessarily works on every project.

For example:

A development team has 10 developers, but only 4 developers are working on the Company Website project.

ProjectMembership allows us to control access at the project level.

We'll automatically add the project creator as a project manager when creating a project.

---

## 6. Project and Task

This is the core relationship of WorkSphere.

One project can have multiple tasks.

Each task belongs to one project.

This is a **one-to-many relationship**.

### Task model

| Field | Type | Purpose |
|---|---|---|
| id | Primary Key | Task ID |
| project_id | Foreign Key | References Project |
| title | CharField | Task title |
| description | TextField | Task description |
| status | Choice Field | TODO, IN_PROGRESS, IN_REVIEW, BLOCKED, DONE |
| priority | Choice Field | LOW, MEDIUM, HIGH, URGENT |
| assigned_to_id | Foreign Key | Assigned user (optional) |
| created_by_id | Foreign Key | User who created the task |
| due_date | DateTime | Task deadline |
| completed_at | DateTime | Completion timestamp |
| created_at | DateTime | Creation date |
| updated_at | DateTime | Last update |

One important decision:

**Initially, each task will have one assignee.**

A task can also remain unassigned.

This keeps the first version manageable. We can support multiple assignees later if necessary.

We'll enforce that an assigned user is an active member of the relevant project.

---

## 7. Task and Comments

One task can have multiple comments.

Each comment belongs to one task.

A user can write multiple comments.

We'll create `TaskComment`.

| Field | Type |
|---|---|
| id | Primary Key |
| task_id | Foreign Key |
| author_id | Foreign Key |
| body | TextField |
| created_at | DateTime |
| updated_at | DateTime |

Example:

```text
Task: Develop Login API

Ritesh:
Login API implementation is completed.

Rahul:
Please check JWT token expiry.

Ritesh:
Updated the token expiry configuration.
```

Only authorized project members should be able to access task comments.

---

## 8. Task and Attachments

Users should be able to upload documents and other files related to tasks.

We'll create `TaskAttachment`.

| Field | Type |
|---|---|
| id | Primary Key |
| task_id | Foreign Key |
| uploaded_by_id | Foreign Key |
| file | FileField |
| original_filename | CharField |
| file_size | BigIntegerField |
| content_type | CharField |
| uploaded_at | DateTime |

We'll implement:
- File type validation.
- File size restrictions.
- Secure file access.
- File deletion.

We'll use Django's file storage system rather than storing actual file contents directly in PostgreSQL.

---

## 9. Activity Logs

Activity logs help track important changes made by users.

Examples:

```text
Ritesh created a project.
Rahul joined the project.
Ritesh created a task.
Ritesh assigned the task to Rahul.
Rahul changed the task status.
Rahul added a comment.
```

We'll create an `ActivityLog` model.

| Field | Type | Purpose |
|---|---|---|
| id | Primary Key | Log ID |
| organization_id | Foreign Key | Organization scope |
| actor_id | Foreign Key | User who performed the action |
| content_type_id | Foreign Key | Type of object being tracked |
| object_id | PositiveBigIntegerField | ID of the tracked object |
| action | CharField | Action performed |
| message | TextField | Human-readable activity |
| metadata | JSONField | Additional structured information |
| created_at | DateTime | Activity timestamp |

For `content_type_id` and `object_id`, we'll use Django's GenericForeignKey mechanism.

This allows us to track activities involving different models, such as projects and tasks.

One limitation: GenericForeignKey does not create a normal database foreign key to the referenced object. We'll account for this when implementing deletion and activity retention.

---

## 10. Notifications

Notifications will be implemented in a later phase.

Examples:

- You have been assigned a task.
- Your task deadline is approaching.
- Someone commented on your task.
- Your task was marked completed.

### Notification model

| Field | Type |
|---|---|
| id | Primary Key |
| recipient_id | Foreign Key |
| actor_id | Foreign Key (optional) |
| organization_id | Foreign Key |
| notification_type | CharField |
| title | CharField |
| message | TextField |
| is_read | BooleanField |
| read_at | DateTimeField |
| created_at | DateTimeField |

We'll also use a generic relationship for the related object, allowing a notification to reference a task, project or comment.

---

# 3. Complete ER Diagram

Now let's bring all the relationships together.

The following is our proposed database ER diagram.

You can paste this Mermaid code into the Mermaid Live Editor to visualize it:

[Mermaid Live Editor](https://mermaid.live/)

```mermaid
erDiagram

    USER ||--o{ ORGANIZATION_MEMBERSHIP : joins
    ORGANIZATION ||--o{ ORGANIZATION_MEMBERSHIP : has

    USER ||--o{ ORGANIZATION : creates

    ORGANIZATION ||--o{ TEAM : contains
    USER ||--o{ TEAM : creates

    TEAM ||--o{ TEAM_MEMBERSHIP : has
    USER ||--o{ TEAM_MEMBERSHIP : joins

    ORGANIZATION ||--o{ PROJECT : owns
    TEAM o|--o{ PROJECT : groups
    USER ||--o{ PROJECT : creates

    PROJECT ||--o{ PROJECT_MEMBERSHIP : has
    USER ||--o{ PROJECT_MEMBERSHIP : joins

    PROJECT ||--o{ TASK : contains
    USER o|--o{ TASK : assigned_to
    USER ||--o{ TASK : creates

    TASK ||--o{ TASK_COMMENT : contains
    USER ||--o{ TASK_COMMENT : writes

    TASK ||--o{ TASK_ATTACHMENT : contains
    USER ||--o{ TASK_ATTACHMENT : uploads

    ORGANIZATION ||--o{ ACTIVITY_LOG : records
    USER o|--o{ ACTIVITY_LOG : performs

    USER ||--o{ NOTIFICATION : receives
    USER o|--o{ NOTIFICATION : triggers
    ORGANIZATION ||--o{ NOTIFICATION : scopes

    USER {
        bigint id PK
        string email UK
        string first_name
        string last_name
        boolean is_active
        datetime date_joined
    }

    ORGANIZATION {
        bigint id PK
        string name
        string slug UK
        text description
        bigint created_by_id FK
        datetime created_at
    }

    ORGANIZATION_MEMBERSHIP {
        bigint id PK
        bigint user_id FK
        bigint organization_id FK
        string role
        datetime joined_at
    }

    TEAM {
        bigint id PK
        bigint organization_id FK
        string name
        text description
        bigint created_by_id FK
        datetime created_at
    }

    TEAM_MEMBERSHIP {
        bigint id PK
        bigint team_id FK
        bigint user_id FK
        string role
        datetime joined_at
    }

    PROJECT {
        bigint id PK
        bigint organization_id FK
        bigint team_id FK
        string name
        string key
        string status
        date start_date
        date due_date
        bigint created_by_id FK
        datetime created_at
    }

    PROJECT_MEMBERSHIP {
        bigint id PK
        bigint project_id FK
        bigint user_id FK
        string role
        datetime joined_at
    }

    TASK {
        bigint id PK
        bigint project_id FK
        string title
        text description
        string status
        string priority
        bigint assigned_to_id FK
        bigint created_by_id FK
        datetime due_date
        datetime completed_at
    }

    TASK_COMMENT {
        bigint id PK
        bigint task_id FK
        bigint author_id FK
        text body
        datetime created_at
    }

    TASK_ATTACHMENT {
        bigint id PK
        bigint task_id FK
        bigint uploaded_by_id FK
        string file
        string original_filename
        bigint file_size
        datetime uploaded_at
    }

    ACTIVITY_LOG {
        bigint id PK
        bigint organization_id FK
        bigint actor_id FK
        bigint content_type_id FK
        bigint object_id
        string action
        text message
        json metadata
        datetime created_at
    }

    NOTIFICATION {
        bigint id PK
        bigint recipient_id FK
        bigint actor_id FK
        bigint organization_id FK
        string notification_type
        string title
        text message
        boolean is_read
        datetime read_at
    }
```

---

# 4. Important Database Design Decisions

Before considering the ER diagram finalized, let's establish a few rules.

These will prevent inconsistencies in our application.

### Rule 1: Every organization has its own data

A user should never be able to access data belonging to an organization they don't belong to.

For example:

Ritesh belongs to Organization A.

Rahul belongs to Organization B.

Ritesh must not be able to access Rahul's projects simply by changing a project ID in the URL.

We'll enforce this through server-side query filtering and permissions.

### Rule 2: Every project belongs to an organization

A project cannot exist independently of an organization.

The project may optionally belong to a team, but that team must belong to the same organization.

### Rule 3: Project membership controls project access

An organization member does not automatically have access to all projects.

They must be included in the appropriate project membership, unless they have an organization-level role that grants broader access.

### Rule 4: Task assignment must be valid

A task can only be assigned to an eligible member of its project.

We will validate this in the business logic and test it.

### Rule 5: Use database constraints wherever possible

Examples:

- Unique organization membership.
- Unique team membership.
- Unique project membership.
- Unique project key within an organization.
- Valid date ranges.
- Valid ownership constraints.

We shouldn't rely exclusively on frontend validation.

---

# 5. Initial Role and Permission Architecture

We'll have three levels of roles.

### Organization roles

| Role | Responsibilities |
|---|---|
| OWNER | Complete organization control |
| ADMIN | Manage members, teams and organization projects |
| MEMBER | Access authorized teams and projects |

### Team roles

| Role | Responsibilities |
|---|---|
| LEAD | Manage team membership and team activities |
| MEMBER | Participate in team activities |

### Project roles

| Role | Responsibilities |
|---|---|
| MANAGER | Manage project settings, members and tasks |
| MEMBER | View project information, create permitted tasks, comment and update assigned tasks |

An organization Owner or Admin has organization-level access.

A Project Manager has management permissions within their project, not across the entire organization.

A Team Lead does not automatically become a Project Manager.

This distinction will be important when we implement custom DRF permission classes.

---

# 6. What We Have Finalized

Here is our Phase 0 progress.

| Task | Description | Status |
|---|---|---|
| 0.1 | Application architecture | Designed |
| 0.2 | Database entities and relationships | Designed |
| 0.3 | Django project structure | Pending |
| 0.4 | Virtual environment and dependencies | Pending |
| 0.5 | PostgreSQL and Django configuration | Pending |

We've now established the core design.

One important thing: this is our proposed initial schema. We can refine individual fields and constraints when implementing each model, but we should avoid changing the fundamental relationships without a good reason.

---

# 7. What I Want You to Understand Before Coding

There are five database concepts we'll use extensively in WorkSphere.

| Concept | Where we'll use it |
|---|---|
| One-to-Many | Organization → Projects |
| Many-to-Many | User ↔ Organization through OrganizationMembership |
| ForeignKey | Task → Project |
| One-to-Many with multiple foreign keys | Task → User (assignee and creator) |
| GenericForeignKey | ActivityLog → Different tracked objects |

I particularly want you to understand why we created intermediate membership tables instead of directly using Django's many-to-many field everywhere.

They allow us to store additional information, such as roles, joining dates and membership status.

That is an important database design concept.

Let's move to **Task 0.3 – Django Project Structure**.

Our objective is to create a clean, maintainable Django structure that can accommodate all WorkSphere modules without becoming difficult to manage.

We'll use a **modular monolithic architecture** with Django apps separated according to their responsibilities.

# 1. Understanding the project structure

First, understand three important concepts:

**Django Project:** The overall application configuration. It contains settings, root URLs, ASGI and WSGI configuration.

**Django Apps:** Independent modules responsible for specific functionality, such as authentication, projects and tasks.

**Application Layers:** Different files and modules within an app that handle database operations, business logic, validation and HTTP requests.

For example, our `projects` app will manage everything related to projects.

It will contain:
- Project models.
- Project serializers.
- Project views.
- Project forms.
- Project business logic.
- Project URLs.
- Project tests.

This separation will help us maintain the application as it grows.

# 2. Proposed Django Project Structure

Here is the structure I recommend for WorkSphere.

```text
worksphere/
│
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── wsgi.py
│   ├── urls.py
│   ├── celery.py
│   │
│   └── settings/
│       ├── __init__.py
│       ├── base.py
│       ├── development.py
│       └── production.py
│
├── apps/
│   ├── __init__.py
│   │
│   ├── accounts/
│   │   ├── migrations/
│   │   ├── tests/
│   │   ├── api/
│   │   │   ├── serializers.py
│   │   │   ├── views.py
│   │   │   ├── urls.py
│   │   │   └── permissions.py
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── managers.py
│   │   ├── admin.py
│   │   ├── forms.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   ├── services.py
│   │   └── selectors.py
│   │
│   ├── organizations/
│   │   ├── migrations/
│   │   ├── tests/
│   │   ├── api/
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── admin.py
│   │   ├── forms.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   ├── services.py
│   │   └── selectors.py
│   │
│   ├── teams/
│   │
│   ├── projects/
│   │
│   ├── tasks/
│   │
│   ├── collaboration/
│   │
│   ├── notifications/
│   │
│   └── analytics/
│
├── templates/
│   ├── base.html
│   ├── includes/
│   ├── registration/
│   └── ...
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── media/
│
├── requirements/
│   ├── base.txt
│   ├── development.txt
│   └── production.txt
│
├── .env
├── .env.example
├── .gitignore
├── manage.py
├── pytest.ini
├── README.md
└── docker-compose.yml
```

This is our target structure, not something we need to create completely on day one.

We'll introduce the applications as we develop them.

# 3. Understanding the Django apps

Let's discuss the responsibilities of each application.

| App | Responsibility |
|---|---|
| accounts | User accounts, authentication and profiles |
| organizations | Organization creation and membership |
| teams | Team creation and membership |
| projects | Project creation and management |
| tasks | Task creation, assignments and workflows |
| collaboration | Comments, attachments and activity logs |
| notifications | In-app and email notifications |
| analytics | Dashboards and reporting |

An important architectural decision:

Each app should own its domain models and business logic.

For example, the `projects` app should not contain the Task model. Task-related database operations should belong to the `tasks` app.

This keeps responsibilities clear.

# 4. Understanding the different files

This is particularly important because you'll be working with these files throughout the project.

Let's take the `projects` app as an example.

### models.py

Responsible for database structure.

Example:

```python
class Project(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
```

It defines how data is stored in PostgreSQL.

### views.py

Responsible for handling browser requests.

For example:
- Display project list.
- Display project details.
- Handle project creation forms.
- Handle project updates.

Since we are using Django Templates, these views will render HTML pages.

### api/serializers.py

Responsible for validating and converting data between Python objects and API representations.

Example:

```python
from rest_framework import serializers
from apps.projects.models import Project


class ProjectSerializer(serializers.ModelSerializer):

    class Meta:
        model = Project
        fields = "__all__"
```

### api/views.py

Responsible for REST API endpoints.

For example:

```text
GET    /api/projects/
POST   /api/projects/
GET    /api/projects/1/
PUT    /api/projects/1/
DELETE /api/projects/1/
```

### forms.py

Responsible for validating data submitted through Django Templates.

We'll use Django Forms and ModelForms for browser-based operations.

### services.py

This is where we'll put important business operations.

For example:

```python
def create_project(...):
    # Validate business rules
    # Create project
    # Add project creator as manager
    # Record activity
    pass
```

Why do we need this?

Imagine project creation involves:
1. Validating organization membership.
2. Creating a project.
3. Adding its creator as project manager.
4. Recording an activity log.

Instead of putting all this logic inside a Django view, we can place it in a service function.

Both template views and API views can reuse that functionality.

### selectors.py

Responsible for complex database read operations.

For example:

```python
def get_organization_projects(organization):
    return Project.objects.filter(
        organization=organization
    ).select_related(
        "organization",
        "team",
        "created_by"
    )
```

This helps keep complicated ORM queries out of our views.

### admin.py

Responsible for registering models in Django Admin.

We'll use Django Admin for internal application management.

### tests/

Contains automated tests for the app.

For example:

```text
tests/
    test_models.py
    test_services.py
    test_views.py
    test_api.py
    test_permissions.py
```

We'll gradually introduce these tests as we build each module.

---

# 5. Why are we separating services and selectors?

I particularly want you to understand this concept because it is useful when building larger Django applications.

Consider a project creation operation.

Without separating business logic:

```python
def create_project(request):

    # Validate request
    # Check organization permissions
    # Create project
    # Add project manager
    # Generate activity log

    return redirect(...)
```

Everything is inside the view.

Now imagine you also want to create projects through DRF.

You might end up duplicating the same business logic in your API view.

Instead, we'll use:

```text
                  Project Creation
                         |
                 Business Service
                    /       \
                   /         \
            Template View   API View
```

Both interfaces call the same service.

This gives us:

- Reusable business logic.
- Cleaner views.
- Easier testing.
- Less code duplication.

One qualification: we won't force every operation into a service function. Simple operations can remain in conventional Django views. We'll introduce this separation where it provides actual value.

# 6. Understanding settings separation

You might have noticed this:

```text
config/
    settings/
        base.py
        development.py
        production.py
```

Why do we need three settings files?

Because development and production environments have different requirements.

### base.py

Contains common configuration:

- Installed applications.
- Middleware.
- Templates.
- Database configuration structure.
- Authentication.
- Static files.
- DRF configuration.

### development.py

Contains development-specific settings:

```python
DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
```

### production.py

Contains production-specific settings:

```python
DEBUG = False
```

We'll also configure secure cookies, allowed hosts, HTTPS-related settings and other production security requirements.

Sensitive values will come from environment variables rather than being hardcoded.

To run the development configuration:

```bash
python manage.py runserver \
--settings=config.settings.development
```

We'll make the production configuration available when deploying.

---

# 7. How Django Templates will fit into our architecture

Since you don't want React or another frontend framework, we'll use Django Templates.

Our template structure will look like this:

```text
templates/
│
├── base.html
│
├── includes/
│   ├── navbar.html
│   ├── sidebar.html
│   └── footer.html
│
├── registration/
│   ├── login.html
│   └── register.html
│
├── accounts/
│   └── profile.html
│
├── organizations/
│   ├── organization_list.html
│   └── organization_detail.html
│
├── projects/
│   ├── project_list.html
│   ├── project_detail.html
│   └── project_create.html
│
└── tasks/
    ├── task_list.html
    ├── task_detail.html
    └── task_create.html
```

We'll use template inheritance.

For example:

```html
{% extends "base.html" %}

{% block content %}

<h1>Projects</h1>

{% endblock %}
```

The API endpoints will operate independently of the HTML templates.

This means the same Django application will support two interfaces:

| Interface | Technology |
|---|---|
| Browser interface | Django Views + Templates + Forms |
| REST API | DRF Views + Serializers |

Both will share the same models and business logic.

---

# 8. Important architectural rules

Before implementing the structure, let's establish some rules.

**Rule 1:** Keep each Django app responsible for its own domain.

**Rule 2:** Don't put business logic directly inside serializers or views when it needs to be reused.

**Rule 3:** Use Django ORM instead of writing raw SQL unnecessarily.

**Rule 4:** Use database constraints for important data-integrity rules.

**Rule 5:** Avoid unnecessary signals. Important operations such as task assignment and project creation should have explicit business logic.

**Rule 6:** Always validate permissions on the backend. Hiding a button in HTML is not authorization.

**Rule 7:** Write tests alongside feature development, rather than leaving all testing until the end.

**Rule 8:** Use transactions for operations that involve multiple related database changes.

