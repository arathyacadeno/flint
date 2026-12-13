import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api";
import EmptyState from "../components/EmptyState";
import ErrorMessage from "../components/ErrorMessage";
import LoadingSpinner from "../components/LoadingSpinner";

const COUNT_LINKS = [
  { key: "materials", label: "Study materials", to: "/materials", icon: "📚" },
  { key: "videos", label: "Videos", to: "/videos", icon: "▶️" },
  { key: "summaries", label: "Summaries", to: "/summaries", icon: "📖" },
  { key: "papers", label: "Previous papers", to: "/papers", icon: "📄" },
  { key: "mock_tests", label: "Mock tests", to: "/mock-tests", icon: "📝" },
  { key: "topics", label: "Quiz topics", to: "/quiz", icon: "🎯" },
];

function MyCourses() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [switching, setSwitching] = useState(null);
  const [message, setMessage] = useState("");
  const [joinCode, setJoinCode] = useState("");
  const [joining, setJoining] = useState(false);

  const load = useCallback(async () => {
    try {
      setError(null);
      const res = await api.get("/api/v1/student/courses");
      setData(res.data);
    } catch (err) {
      console.error("Could not load enrolled courses:", err);
      setError(err?.response?.data?.detail || "Could not load your courses. Please try again.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const activate = async (classId) => {
    setSwitching(classId);
    setMessage("");
    try {
      const res = await api.post(`/api/v1/student/courses/${classId}/activate`);
      setMessage(res.data.message);
      await load();
    } catch (err) {
      setMessage(err?.response?.data?.detail || "Could not switch course.");
    } finally {
      setSwitching(null);
    }
  };

  const joinClass = async (event) => {
    event.preventDefault();
    if (!joinCode.trim()) return;
    setJoining(true);
    setMessage("");
    try {
      const res = await api.post("/api/v1/classes/join", { join_code: joinCode.trim() });
      setMessage(res.data.message || "Class joined.");
      setJoinCode("");
      await load();
    } catch (err) {
      setMessage(err?.response?.data?.detail || "Could not join that class.");
    } finally {
      setJoining(false);
    }
  };

  if (loading) return <LoadingSpinner message="Loading your courses..." />;
  if (error) return <ErrorMessage error={error} onRetry={load} />;

  const courses = data?.courses || [];

  return (
    <div className="my-courses-page">
      <div className="page-header-row">
        <div>
          <h2>My Courses</h2>
          <p className="page-subtitle">
            Everything in StudyMatch is matched to your active course. Switch course to change what you see.
          </p>
        </div>
      </div>

      <section className="my-courses-join">
        <form onSubmit={joinClass} className="my-courses-join-form">
          <label htmlFor="join-code">Join a class with a code from your teacher</label>
          <div className="my-courses-join-row">
            <input
              id="join-code"
              className="search-input"
              value={joinCode}
              onChange={(e) => setJoinCode(e.target.value.toUpperCase())}
              placeholder="e.g. A1B2C3D4"
              maxLength={16}
            />
            <button className="action-btn-primary" type="submit" disabled={joining || !joinCode.trim()}>
              {joining ? "Joining..." : "Join class"}
            </button>
          </div>
        </form>
        {message && <p className="my-courses-message" role="status">{message}</p>}
      </section>

      {courses.length === 0 ? (
        <EmptyState
          icon="🎒"
          title="No course yet"
          message="Add your course in My Profile or join a class with a code from your teacher."
        />
      ) : (
        <div className="my-courses-grid">
          {courses.map((course) => (
            <article
              key={`${course.class_id ?? "profile"}-${course.course}-${course.academic_year}`}
              className={`my-course-card ${course.is_active ? "active" : ""}`}
            >
              <div className="my-course-top">
                <div>
                  <h3>{course.course}</h3>
                  <p className="my-course-meta">
                    {[course.curriculum, course.academic_year].filter(Boolean).join(" · ") || "No institution set"}
                  </p>
                  {course.class_name && (
                    <p className="my-course-meta">
                      Class: {course.class_name}
                      {course.teacher_name ? ` · Teacher: ${course.teacher_name}` : ""}
                    </p>
                  )}
                </div>
                {course.is_active ? (
                  <span className="match-badge match-high">Active course</span>
                ) : (
                  course.class_id && (
                    <button
                      className="action-btn-secondary"
                      onClick={() => activate(course.class_id)}
                      disabled={switching === course.class_id}
                    >
                      {switching === course.class_id ? "Switching..." : "Switch to this course"}
                    </button>
                  )
                )}
              </div>

              <div className="my-course-counts">
                {COUNT_LINKS.map((item) => (
                  <div className="my-course-count" key={item.key}>
                    <span aria-hidden="true">{item.icon}</span>
                    <strong>{course.counts?.[item.key] ?? 0}</strong>
                    <span>{item.label}</span>
                  </div>
                ))}
              </div>

              {course.subjects?.length > 0 && (
                <div className="my-course-subjects">
                  <h4>Subjects</h4>
                  <div className="pills-wrap">
                    {course.subjects.map((subject) => (
                      <span className="summary-subj-badge" key={subject.id}>
                        {subject.name}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="my-course-skills">
                <span className="my-skill my-skill-weak">{course.skills?.weak ?? 0} weak</span>
                <span className="my-skill my-skill-average">{course.skills?.average ?? 0} average</span>
                <span className="my-skill my-skill-strong">{course.skills?.strong ?? 0} strong</span>
                <span className="my-course-meta">topics in this course</span>
              </div>

              {course.is_active && (
                <div className="my-course-links">
                  {COUNT_LINKS.map((item) => (
                    <Link key={item.key} to={item.to} className="my-course-link">
                      {item.label} →
                    </Link>
                  ))}
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

export default MyCourses;
