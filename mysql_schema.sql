DROP DATABASE IF EXISTS edu_agent_plus;

CREATE DATABASE edu_agent_plus
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE edu_agent_plus;

CREATE TABLE IF NOT EXISTS users (
  id            VARCHAR(80) PRIMARY KEY,
  username      VARCHAR(64) NOT NULL UNIQUE,
  password_hash VARCHAR(128) NOT NULL,
  password_salt VARCHAR(64) NOT NULL,
  role          VARCHAR(20) NOT NULL DEFAULT 'teacher',
  full_name     VARCHAR(100) NOT NULL DEFAULT '',
  active        TINYINT(1) NOT NULL DEFAULT 1,
  created_by    VARCHAR(80),
  created_at    VARCHAR(40) NOT NULL,
  updated_at    VARCHAR(40) NOT NULL,
  CONSTRAINT chk_users_role CHECK (role IN ('admin', 'teacher', 'student'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_users_role_active ON users(role, active);
CREATE INDEX idx_users_updated ON users(updated_at DESC);

CREATE TABLE IF NOT EXISTS resource_courses (
  id             VARCHAR(80) PRIMARY KEY,
  owner_user_id  VARCHAR(80) NOT NULL,
  title          VARCHAR(120) NOT NULL,
  subject        VARCHAR(50) NOT NULL DEFAULT 'Python',
  description    TEXT NOT NULL,
  favorite       TINYINT(1) NOT NULL DEFAULT 0,
  created_at     VARCHAR(40) NOT NULL,
  updated_at     VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_resource_courses_owner_updated ON resource_courses(owner_user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS resource_chapters (
  id             VARCHAR(80) PRIMARY KEY,
  owner_user_id  VARCHAR(80) NOT NULL,
  course_id      VARCHAR(80) NOT NULL,
  title          VARCHAR(120) NOT NULL,
  description    TEXT NOT NULL,
  sort_order     INT NOT NULL DEFAULT 0,
  created_at     VARCHAR(40) NOT NULL,
  updated_at     VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_resource_chapters_course ON resource_chapters(owner_user_id, course_id, sort_order, updated_at DESC);

CREATE TABLE IF NOT EXISTS knowledge_points (
  id             VARCHAR(80) PRIMARY KEY,
  owner_user_id  VARCHAR(80) NOT NULL,
  course_id      VARCHAR(80) NOT NULL,
  chapter_id     VARCHAR(80),
  title          VARCHAR(120) NOT NULL,
  description    TEXT NOT NULL,
  tags_json      LONGTEXT NOT NULL,
  sort_order     INT NOT NULL DEFAULT 0,
  created_at     VARCHAR(40) NOT NULL,
  updated_at     VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_knowledge_points_course ON knowledge_points(owner_user_id, course_id, chapter_id, sort_order, updated_at DESC);

CREATE TABLE IF NOT EXISTS knowledge_documents (
  id                 VARCHAR(80) PRIMARY KEY,
  owner_user_id      VARCHAR(80) NOT NULL,
  title              VARCHAR(120) NOT NULL,
  subject            VARCHAR(50) NOT NULL DEFAULT 'Python',
  course_id          VARCHAR(80),
  chapter_id         VARCHAR(80),
  knowledge_point_id VARCHAR(80),
  filename           VARCHAR(200) NOT NULL DEFAULT '',
  content            LONGTEXT NOT NULL,
  summary            TEXT NOT NULL,
  favorite           TINYINT(1) NOT NULL DEFAULT 0,
  created_at         VARCHAR(40) NOT NULL,
  updated_at         VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_knowledge_documents_owner_updated ON knowledge_documents(owner_user_id, updated_at DESC);
CREATE INDEX idx_knowledge_documents_scope ON knowledge_documents(owner_user_id, course_id, chapter_id, knowledge_point_id);

CREATE TABLE IF NOT EXISTS teaching_assignments (
  id                 VARCHAR(80) PRIMARY KEY,
  owner_user_id      VARCHAR(80) NOT NULL,
  title              VARCHAR(120) NOT NULL,
  subject            VARCHAR(50) NOT NULL DEFAULT 'Python',
  question           LONGTEXT NOT NULL,
  standard_answer    LONGTEXT NOT NULL,
  knowledge_point_id VARCHAR(80),
  due_at             VARCHAR(40) NOT NULL DEFAULT '',
  status             VARCHAR(20) NOT NULL DEFAULT 'draft',
  created_at         VARCHAR(40) NOT NULL,
  updated_at         VARCHAR(40) NOT NULL,
  CONSTRAINT chk_teaching_assignments_status CHECK (status IN ('draft', 'published', 'grading', 'completed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_teaching_assignments_owner_updated ON teaching_assignments(owner_user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS assignment_submissions (
  id                 VARCHAR(80) PRIMARY KEY,
  owner_user_id      VARCHAR(80) NOT NULL,
  assignment_id      VARCHAR(80) NOT NULL,
  student_name       VARCHAR(100) NOT NULL,
  student_identifier VARCHAR(50) NOT NULL DEFAULT '',
  answer             LONGTEXT NOT NULL,
  status             VARCHAR(20) NOT NULL DEFAULT 'pending',
  total_score        INT,
  confidence         DOUBLE,
  feedback           TEXT,
  rubric_json        LONGTEXT,
  suggestions_json   LONGTEXT,
  review_feedback    TEXT,
  reviewed_at        VARCHAR(40),
  created_at         VARCHAR(40) NOT NULL,
  updated_at         VARCHAR(40) NOT NULL,
  student_user_id    VARCHAR(80),
  class_id           VARCHAR(80),
  CONSTRAINT chk_assignment_submissions_status CHECK (status IN ('pending', 'graded', 'review_required', 'reviewed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_assignment_submissions_assignment ON assignment_submissions(owner_user_id, assignment_id, status, updated_at DESC);

CREATE TABLE IF NOT EXISTS class_groups (
  id             VARCHAR(80) PRIMARY KEY,
  owner_user_id  VARCHAR(80) NOT NULL,
  name           VARCHAR(120) NOT NULL,
  subject        VARCHAR(50) NOT NULL DEFAULT '',
  grade          VARCHAR(50) NOT NULL DEFAULT '',
  description    TEXT NOT NULL,
  invite_code    VARCHAR(20) NOT NULL DEFAULT '',
  active         TINYINT(1) NOT NULL DEFAULT 1,
  created_at     VARCHAR(40) NOT NULL,
  updated_at     VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_class_groups_owner_updated ON class_groups(owner_user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS class_students (
  id                  VARCHAR(80) PRIMARY KEY,
  owner_user_id       VARCHAR(80) NOT NULL,
  class_id            VARCHAR(80) NOT NULL,
  user_id             VARCHAR(80) NOT NULL,
  student_name        VARCHAR(100) NOT NULL,
  student_identifier  VARCHAR(50) NOT NULL DEFAULT '',
  username            VARCHAR(64) NOT NULL,
  active              TINYINT(1) NOT NULL DEFAULT 1,
  created_at          VARCHAR(40) NOT NULL,
  updated_at          VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_class_students_class ON class_students(owner_user_id, class_id, updated_at DESC);
CREATE INDEX idx_class_students_user ON class_students(user_id, active);

CREATE TABLE IF NOT EXISTS class_assignment_links (
  id             VARCHAR(80) PRIMARY KEY,
  owner_user_id  VARCHAR(80) NOT NULL,
  class_id       VARCHAR(80) NOT NULL,
  assignment_id  VARCHAR(80) NOT NULL,
  created_at     VARCHAR(40) NOT NULL,
  updated_at     VARCHAR(40) NOT NULL,
  UNIQUE KEY idx_class_assignment_unique (owner_user_id, class_id, assignment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_class_assignment_assignment ON class_assignment_links(owner_user_id, assignment_id);

CREATE TABLE IF NOT EXISTS submissions (
  id               VARCHAR(80) PRIMARY KEY,
  owner_user_id    VARCHAR(80) NOT NULL,
  title            VARCHAR(120) NOT NULL DEFAULT '作业批改记录',
  subject          VARCHAR(50) NOT NULL DEFAULT 'Python',
  question         LONGTEXT NOT NULL,
  content          LONGTEXT NOT NULL,
  standard_answer  LONGTEXT NOT NULL,
  submitted_at     VARCHAR(40),
  status           VARCHAR(20) NOT NULL DEFAULT 'pending',
  total_score      INT,
  confidence       DOUBLE,
  feedback         TEXT,
  rubric_json      LONGTEXT,
  suggestions_json LONGTEXT,
  favorite         TINYINT(1) NOT NULL DEFAULT 0,
  thread_id        VARCHAR(120),
  created_at       VARCHAR(40) NOT NULL,
  updated_at       VARCHAR(40) NOT NULL,
  CONSTRAINT chk_submissions_status CHECK (status IN ('pending', 'graded', 'review_required', 'reviewed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_submissions_owner_status ON submissions(owner_user_id, status, updated_at DESC);
CREATE INDEX idx_submissions_thread ON submissions(thread_id);

CREATE TABLE IF NOT EXISTS question_sets (
  id                 VARCHAR(80) PRIMARY KEY,
  owner_user_id      VARCHAR(80) NOT NULL,
  title              VARCHAR(120) NOT NULL,
  subject            VARCHAR(50) NOT NULL DEFAULT 'Python',
  topic              VARCHAR(120) NOT NULL DEFAULT '',
  difficulty         VARCHAR(20) NOT NULL DEFAULT 'medium',
  question_type      VARCHAR(40) NOT NULL DEFAULT 'choice',
  question_count     INT NOT NULL DEFAULT 0,
  questions_json     LONGTEXT NOT NULL,
  favorite           TINYINT(1) NOT NULL DEFAULT 0,
  knowledge_point_id VARCHAR(80),
  source_thread_id   VARCHAR(120),
  created_at         VARCHAR(40) NOT NULL,
  updated_at         VARCHAR(40) NOT NULL,
  CONSTRAINT chk_question_sets_difficulty CHECK (difficulty IN ('easy', 'medium', 'hard'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_question_sets_owner_updated ON question_sets(owner_user_id, updated_at DESC);
CREATE INDEX idx_question_sets_subject_topic ON question_sets(owner_user_id, subject, topic);

CREATE TABLE IF NOT EXISTS course_plans (
  id                VARCHAR(80) PRIMARY KEY,
  owner_user_id     VARCHAR(80) NOT NULL,
  title             VARCHAR(120) NOT NULL,
  subject           VARCHAR(50) NOT NULL DEFAULT 'Python',
  topic             VARCHAR(120) NOT NULL DEFAULT '',
  target_audience   TEXT NOT NULL,
  duration          VARCHAR(80) NOT NULL DEFAULT '',
  objectives_json   LONGTEXT NOT NULL,
  outline_json      LONGTEXT NOT NULL,
  materials_json    LONGTEXT NOT NULL,
  assessment        TEXT NOT NULL,
  notes             TEXT NOT NULL,
  content           LONGTEXT NOT NULL,
  favorite          TINYINT(1) NOT NULL DEFAULT 0,
  knowledge_point_id VARCHAR(80),
  source_thread_id  VARCHAR(120),
  document_filename VARCHAR(200) NOT NULL DEFAULT '',
  created_at        VARCHAR(40) NOT NULL,
  updated_at        VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_course_plans_owner_updated ON course_plans(owner_user_id, updated_at DESC);
CREATE INDEX idx_course_plans_subject_topic ON course_plans(owner_user_id, subject, topic);

CREATE TABLE IF NOT EXISTS review_tasks (
  id             VARCHAR(80) PRIMARY KEY,
  owner_user_id  VARCHAR(80) NOT NULL,
  object_type    VARCHAR(30) NOT NULL,
  object_id      VARCHAR(80) NOT NULL,
  thread_id      VARCHAR(120),
  reason         TEXT NOT NULL,
  status         VARCHAR(20) NOT NULL DEFAULT 'pending',
  score_before   INT,
  score_after    INT,
  feedback       TEXT,
  created_at     VARCHAR(40) NOT NULL,
  reviewed_at    VARCHAR(40),
  updated_at     VARCHAR(40) NOT NULL,
  CONSTRAINT chk_review_tasks_object_type CHECK (object_type IN ('submission', 'exam', 'course_plan', 'question_set')),
  CONSTRAINT chk_review_tasks_status CHECK (status IN ('pending', 'approved', 'modified', 'rejected'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_review_tasks_owner_status ON review_tasks(owner_user_id, status, created_at DESC);
CREATE INDEX idx_review_tasks_object ON review_tasks(object_type, object_id);
CREATE INDEX idx_review_tasks_thread ON review_tasks(thread_id);

CREATE TABLE IF NOT EXISTS conversations (
  thread_id   VARCHAR(120) PRIMARY KEY,
  user_id     VARCHAR(80) NOT NULL,
  title       VARCHAR(120) NOT NULL,
  created_at  VARCHAR(40) NOT NULL,
  updated_at  VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_conv_user ON conversations(user_id, updated_at DESC);

INSERT INTO users(
  id, username, password_hash, password_salt, role, full_name,
  active, created_by, created_at, updated_at
) VALUES(
  '00000000-0000-0000-0000-000000000001',
  'admin',
  '41209101c72c806d6df507033ab189e1ac87abbca6292f7a2fc0f373875f0a4d',
  'default_admin_salt',
  'admin',
  'Super Admin',
  1,
  NULL,
  UTC_TIMESTAMP(),
  UTC_TIMESTAMP()
) ON DUPLICATE KEY UPDATE username = username;
