import { useState } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import "./App.css";
import TeacherManagement from "./pages/TeacherManagement";
import Home from "./pages/Home";
import Login from "./Login";
import Register from "./Register";
import Layout from "./components/Layout";

import StudentDashboard from "./pages/StudentDashboard";
import TopicQuiz from "./pages/TopicQuiz";
import StudyGroups from "./pages/StudyGroups";
import StudyMaterials from "./pages/StudyMaterials";
import CourseVideos from "./pages/CourseVideos";
import MyCourses from "./pages/MyCourses";
import CourseGuidance from "./pages/CourseGuidance";
import AIMentor from "./pages/AIMentor";
import MockTests from "./pages/MockTests";
import CourseSummaries from "./pages/CourseSummaries";
import PreviousPapers from "./pages/PreviousPapers";
import StudentProfile from "./pages/StudentProfile";
import TeacherDashboard from "./pages/TeacherDashboard";
import TeacherClassesPage from "./pages/TeacherClassesPage";
import TeacherCurriculumPage from "./pages/TeacherCurriculumPage";
import TeacherQuizzesPage from "./pages/TeacherQuizzesPage";
import TeacherGroupsPage from "./pages/TeacherGroupsPage";
import TeacherCounsellingPage from "./pages/TeacherCounsellingPage";
import TeacherRevisionNotesPage from "./pages/TeacherRevisionNotesPage";
import AdminDashboard from "./pages/AdminDashboard";
import AdminManagementPage from "./pages/AdminManagementPage";

function getDefaultRouteForUser(user) {
  if (!user) return "/login";
  if (user.role === "admin") return "/admin";
  if (user.role === "teacher") return "/teacher";
  return "/dashboard";
}

function App() {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem("studymatch_user");
    return saved ? JSON.parse(saved) : null;
  });

  const handleLogin = (userData) => {
    const userObj = {
      id: userData.student_id,
      name: userData.name,
      email: userData.email,
      role: userData.role,
    };
    setUser(userObj);
  };

  const handleLogout = () => {
    localStorage.removeItem("studymatch_token");
    localStorage.removeItem("studymatch_user");
    setUser(null);
  };

  return (
    <BrowserRouter>
      <Routes>
        {/* Public Homepage Route */}
        <Route
          path="/"
          element={<Home user={user} onLogout={handleLogout} />}
        />

        {/* Public Auth Routes */}
        <Route
          path="/login"
          element={
            !user ? (
              <div className="auth-wrapper">
                <Login
                  onLogin={handleLogin}
                  onSwitchToRegister={() => (window.location.href = "/register")}
                />
              </div>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/register"
          element={
            !user ? (
              <div className="auth-wrapper">
                <Register onSwitchToLogin={() => (window.location.href = "/login")} />
              </div>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        {/* Protected App Routes */}
        <Route
          path="/dashboard"
          element={
            user ? (
              user.role === "admin" ? (
                <Navigate to="/admin" replace />
              ) : user.role === "teacher" ? (
                <Navigate to="/teacher" replace />
              ) : (
                <Layout user={user} onLogout={handleLogout}>
                  <StudentDashboard user={user} />
                </Layout>
              )
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

        <Route
          path="/profile"
          element={
            user && user.role === "student" ? (
              <Layout user={user} onLogout={handleLogout}>
                <StudentProfile user={user} />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/quiz"
          element={
            !user ? (
              <Navigate to="/login" replace />
            ) : user.role === "student" ? (
              <Layout user={user} onLogout={handleLogout}>
                <TopicQuiz user={user} />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/groups"
          element={
            !user ? (
              <Navigate to="/login" replace />
            ) : user.role === "teacher" ? (
              <Navigate to="/teacher/groups" replace />
            ) : (
              <Layout user={user} onLogout={handleLogout}>
                <StudyGroups user={user} />
              </Layout>
            )
          }
        />

        <Route
          path="/materials"
          element={
            user ? (
              <Layout user={user} onLogout={handleLogout}>
                <StudyMaterials user={user} />
              </Layout>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

        <Route
          path="/courses"
          element={
            !user ? (
              <Navigate to="/login" replace />
            ) : user.role === "student" ? (
              <Layout user={user} onLogout={handleLogout}>
                <MyCourses />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/videos"
          element={
            !user ? (
              <Navigate to="/login" replace />
            ) : user.role === "student" || user.role === "teacher" ? (
              <Layout user={user} onLogout={handleLogout}>
                <CourseVideos user={user} />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/guidance"
          element={
            !user ? (
              <Navigate to="/login" replace />
            ) : user.role === "student" ? (
              <Layout user={user} onLogout={handleLogout}>
                <CourseGuidance user={user} />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/mentor"
          element={
            user ? (
              <Layout user={user} onLogout={handleLogout}>
                <AIMentor user={user} />
              </Layout>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

        <Route
          path="/mock-tests"
          element={
            !user ? (
              <Navigate to="/login" replace />
            ) : user.role === "student" ? (
              <Layout user={user} onLogout={handleLogout}>
                <MockTests user={user} />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/summaries"
          element={
            user ? (
              <Layout user={user} onLogout={handleLogout}>
                <CourseSummaries user={user} />
              </Layout>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

        <Route
          path="/papers"
          element={
            user ? (
              <Layout user={user} onLogout={handleLogout}>
                <PreviousPapers user={user} />
              </Layout>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

        <Route
          path="/teacher"
          element={
            user && user.role === "teacher" ? (
              <Layout user={user} onLogout={handleLogout}>
                <TeacherDashboard user={user} />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/admin"
          element={
            user && user.role === "admin" ? (
              <Layout user={user} onLogout={handleLogout}>
                <AdminDashboard user={user} />
              </Layout>
            ) : (
              <Navigate to={user ? "/dashboard" : "/login"} replace />
            )
          }
        />

        <Route
          path="/admin/manage"
          element={
            user && user.role === "admin" ? (
              <Navigate to="/admin/manage/teacher-requests" replace />
            ) : (
              <Navigate to={user ? "/dashboard" : "/login"} replace />
            )
          }
        />

        <Route
          path="/admin/manage/teacher-requests"
          element={
            user && user.role === "admin" ? (
              <Layout user={user} onLogout={handleLogout}>
                <AdminManagementPage view="teacher-requests" />
              </Layout>
            ) : (
              <Navigate to={user ? "/dashboard" : "/login"} replace />
            )
          }
        />

        <Route
          path="/admin/manage/accounts"
          element={
            user && user.role === "admin" ? (
              <Layout user={user} onLogout={handleLogout}>
                <AdminManagementPage view="accounts" />
              </Layout>
            ) : (
              <Navigate to={user ? "/dashboard" : "/login"} replace />
            )
          }
        />

        <Route
          path="/admin/manage/classes"
          element={
            user && user.role === "admin" ? (
              <Layout user={user} onLogout={handleLogout}>
                <AdminManagementPage view="classes" />
              </Layout>
            ) : (
              <Navigate to={user ? "/dashboard" : "/login"} replace />
            )
          }
        />

        <Route
          path="/admin/manage/content"
          element={
            user && user.role === "admin" ? (
              <Layout user={user} onLogout={handleLogout}>
                <AdminManagementPage view="content" />
              </Layout>
            ) : (
              <Navigate to={user ? "/dashboard" : "/login"} replace />
            )
          }
        />

        <Route
          path="/teacher/classes"
          element={
            user && user.role === "teacher" ? (
              <Layout user={user} onLogout={handleLogout}>
                <TeacherClassesPage user={user} />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/teacher/curriculum"
          element={
            user && user.role === "teacher" ? (
              <Layout user={user} onLogout={handleLogout}>
                <TeacherCurriculumPage />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/teacher/quizzes"
          element={
            user && user.role === "teacher" ? (
              <Layout user={user} onLogout={handleLogout}>
                <TeacherQuizzesPage />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/teacher/groups"
          element={
            user && user.role === "teacher" ? (
              <Layout user={user} onLogout={handleLogout}>
                <TeacherGroupsPage />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/teacher/counselling"
          element={
            user && user.role === "teacher" ? (
              <Layout user={user} onLogout={handleLogout}>
                <TeacherCounsellingPage />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/teacher/revision-notes"
          element={
            user && user.role === "teacher" ? (
              <Layout user={user} onLogout={handleLogout}>
                <TeacherRevisionNotesPage />
              </Layout>
            ) : (
              <Navigate to={getDefaultRouteForUser(user)} replace />
            )
          }
        />

        <Route
          path="/teacher/manage"
          element={
            user?.role === "admin" ? (
              <Navigate to="/admin/manage/content" replace />
            ) : user?.role === "teacher" ? (
              <Navigate to="/teacher/curriculum" replace />
            ) : (
              <Navigate to={user ? "/dashboard" : "/login"} replace />
            )
          }
        />
        <Route
          path="*"
          element={<Navigate to={getDefaultRouteForUser(user)} replace />}
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
