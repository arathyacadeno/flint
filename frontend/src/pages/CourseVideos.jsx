import { useCallback, useEffect, useMemo, useState } from "react";
import api from "../api";
import EmptyState from "../components/EmptyState";
import ErrorMessage from "../components/ErrorMessage";
import LoadingSpinner from "../components/LoadingSpinner";

function buildYouTubeSearchUrl(course, semester, topic) {
  const query = [course, semester, topic].filter(Boolean).join(" ");
  return `https://www.youtube.com/results?search_query=${encodeURIComponent(query)}`;
}

const EMPTY_FORM = {
  title: "",
  url: "",
  subject: "",
  topic: "",
  description: "",
  classId: "",
};

function CourseVideos({ user }) {
  const isTeacher = user?.role === "teacher";
  const [profile, setProfile] = useState(null);
  const [classes, setClasses] = useState([]);
  const [videos, setVideos] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [activeSubject, setActiveSubject] = useState("All");
  const [search, setSearch] = useState("");
  const [topic, setTopic] = useState("");
  const [playing, setPlaying] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formMessage, setFormMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    try {
      setError(null);
      const requests = [api.get("/api/v1/videos")];
      requests.push(isTeacher ? api.get("/api/v1/classes") : api.get("/profile/me"));
      const [videoRes, extraRes] = await Promise.all(requests);
      setVideos(videoRes.data.items || []);
      setSubjects(videoRes.data.subjects || []);
      if (isTeacher) setClasses(extraRes.data || []);
      else setProfile(extraRes.data || null);
    } catch (err) {
      console.error("Could not load course videos:", err);
      setError(err?.response?.data?.detail || "Could not load course videos. Check your connection and try again.");
    } finally {
      setLoading(false);
    }
  }, [isTeacher]);

  useEffect(() => {
    load();
  }, [load]);

  const course = profile?.course?.trim();

  const visibleVideos = useMemo(() => {
    const term = search.trim().toLowerCase();
    return videos.filter((video) => {
      if (activeSubject !== "All" && video.subject !== activeSubject) return false;
      if (!term) return true;
      return [video.title, video.subject, video.topic, video.description]
        .filter(Boolean)
        .some((value) => value.toLowerCase().includes(term));
    });
  }, [videos, activeSubject, search]);

  const handleYouTubeSearch = (event) => {
    event.preventDefault();
    const searchTopic = topic.trim();
    if (!course || !searchTopic) return;
    window.open(buildYouTubeSearchUrl(course, profile.semester, searchTopic), "_blank", "noopener,noreferrer");
  };

  const handleAdd = async (event) => {
    event.preventDefault();
    const target = classes.find((c) => String(c.id) === String(form.classId));
    if (!target) {
      setFormMessage("Choose the class (course) this video is for.");
      return;
    }
    setSaving(true);
    setFormMessage("");
    try {
      await api.post("/api/v1/videos", {
        title: form.title,
        url: form.url,
        subject: form.subject,
        topic: form.topic || null,
        description: form.description || null,
        course: target.course,
        curriculum: target.curriculum,
        academic_year: target.academic_year,
      });
      setForm(EMPTY_FORM);
      setFormMessage("Video added.");
      await load();
    } catch (err) {
      const detail = err?.response?.data?.detail;
      setFormMessage(typeof detail === "string" ? detail : "Could not add the video. Check the fields and link.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (video) => {
    if (!window.confirm(`Delete "${video.title}"?`)) return;
    try {
      await api.delete(`/api/v1/videos/${video.id}`);
      if (playing === video.id) setPlaying(null);
      await load();
    } catch (err) {
      setFormMessage(err?.response?.data?.detail || "Could not delete the video.");
    }
  };

  const setField = (key) => (event) => setForm((f) => ({ ...f, [key]: event.target.value }));

  return (
    <div className="course-videos-page">
      <div className="page-header-row">
        <div>
          <h2>Course Videos</h2>
          <p className="page-subtitle">
            {isTeacher
              ? "Add video lessons for the courses you teach. Students see them for their course only."
              : "Video lessons your teachers added for your course, plus a YouTube topic search."}
          </p>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner message="Loading videos..." />
      ) : error ? (
        <ErrorMessage error={error} onRetry={load} />
      ) : (
        <>
          {isTeacher && (
            <section className="course-video-search-panel">
              <h3>Add a video</h3>
              {classes.length === 0 ? (
                <p>Create a class first (Classes &amp; Marks) so videos can be linked to a course.</p>
              ) : (
                <form className="video-add-form" onSubmit={handleAdd}>
                  <select className="search-input" value={form.classId} onChange={setField("classId")} required>
                    <option value="">Select class / course</option>
                    {classes.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name} — {c.course} ({c.academic_year})
                      </option>
                    ))}
                  </select>
                  <input className="search-input" placeholder="Title" value={form.title} onChange={setField("title")} required minLength={2} />
                  <input className="search-input" placeholder="Video link (YouTube or other https link)" value={form.url} onChange={setField("url")} required type="url" />
                  <input className="search-input" placeholder="Subject" value={form.subject} onChange={setField("subject")} required />
                  <input className="search-input" placeholder="Topic (optional)" value={form.topic} onChange={setField("topic")} />
                  <textarea className="search-input" placeholder="Short description (optional)" value={form.description} onChange={setField("description")} rows={2} />
                  <button className="action-btn-primary" type="submit" disabled={saving}>
                    {saving ? "Adding..." : "Add video"}
                  </button>
                </form>
              )}
              {formMessage && <p className="my-courses-message" role="status">{formMessage}</p>}
            </section>
          )}

          {!isTeacher && !course ? (
            <EmptyState
              icon="📺"
              title="Add your current course"
              message="Course videos are matched to your course. Complete your course details in My Profile or join a class."
            />
          ) : (
            <>
              {!isTeacher && (
                <section className="course-video-context">
                  <div>
                    <span className="course-video-eyebrow">VIDEOS FOR YOUR COURSE</span>
                    <h3>{course}</h3>
                    {profile?.semester && <p>{profile.semester}</p>}
                  </div>
                  <span className="course-video-live-badge">{videos.length} from your teachers</span>
                </section>
              )}

              <div className="video-toolbar">
                <input
                  className="search-input"
                  type="search"
                  placeholder="Search videos by title, subject or topic"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  aria-label="Search videos"
                />
                <div className="subject-tabs-bar">
                  {["All", ...subjects].map((name) => (
                    <button
                      key={name}
                      className={`subject-tab ${activeSubject === name ? "active" : ""}`}
                      onClick={() => setActiveSubject(name)}
                      type="button"
                    >
                      {name}
                    </button>
                  ))}
                </div>
              </div>

              {visibleVideos.length === 0 ? (
                <EmptyState
                  icon="🎬"
                  title={videos.length === 0 ? "No videos added yet" : "No videos match your search"}
                  message={
                    videos.length === 0
                      ? isTeacher
                        ? "Add the first video above."
                        : "Your teachers haven't added videos for this course yet. You can search YouTube below."
                      : "Try a different subject or search term."
                  }
                />
              ) : (
                <div className="video-grid">
                  {visibleVideos.map((video) => (
                    <article className="video-card" key={video.id}>
                      {playing === video.id && video.embed_url ? (
                        <div className="video-frame">
                          <iframe
                            src={video.embed_url}
                            title={video.title}
                            allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen"
                            allowFullScreen
                            referrerPolicy="strict-origin-when-cross-origin"
                          />
                        </div>
                      ) : (
                        <button
                          type="button"
                          className="video-thumb"
                          onClick={() =>
                            video.embed_url
                              ? setPlaying(video.id)
                              : window.open(video.watch_url, "_blank", "noopener,noreferrer")
                          }
                          aria-label={`Play ${video.title}`}
                        >
                          {video.video_id && (
                            <img
                              src={`https://i.ytimg.com/vi/${video.video_id}/mqdefault.jpg`}
                              alt=""
                              loading="lazy"
                            />
                          )}
                          <span className="video-play">▶</span>
                        </button>
                      )}
                      <div className="video-card-body">
                        <div className="summary-card-top">
                          <span className="summary-subj-badge">{video.subject}</span>
                          {video.topic && <span className="summary-topic-badge">📌 {video.topic}</span>}
                        </div>
                        <h3 className="summary-title">{video.title}</h3>
                        {video.description && <p className="summary-overview">{video.description}</p>}
                        <p className="my-course-meta">
                          {video.added_by_name ? `Added by ${video.added_by_name}` : "Added by a teacher"}
                        </p>
                        <div className="video-actions">
                          <a href={video.watch_url} target="_blank" rel="noopener noreferrer" className="action-btn-secondary">
                            Open ↗
                          </a>
                          {isTeacher && (
                            <button className="action-btn-secondary" type="button" onClick={() => handleDelete(video)}>
                              Delete
                            </button>
                          )}
                        </div>
                      </div>
                    </article>
                  ))}
                </div>
              )}

              {!isTeacher && course && (
                <section className="course-video-search-panel">
                  <h3>Search YouTube for a topic</h3>
                  <p>Opens YouTube in a new tab. External results are not reviewed by your teachers.</p>
                  <form className="course-video-search-form" onSubmit={handleYouTubeSearch}>
                    <label htmlFor="course-video-topic">Topic</label>
                    <input
                      id="course-video-topic"
                      type="search"
                      value={topic}
                      onChange={(event) => setTopic(event.target.value)}
                      placeholder="For example, Web Development"
                      required
                    />
                    <button className="action-btn-primary" type="submit">
                      Search YouTube
                    </button>
                  </form>
                </section>
              )}
            </>
          )}
        </>
      )}
    </div>
  );
}

export default CourseVideos;
