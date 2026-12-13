import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("../api", () => ({
  default: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
}));
import api from "../api";
import MyCourses from "../pages/MyCourses";
import CourseVideos from "../pages/CourseVideos";

const counts = { subjects: 2, topics: 5, materials: 7, summaries: 3, videos: 1, papers: 2, mock_tests: 1 };
const coursesPayload = {
  active_course: { course: "Diploma in Computer Engineering" },
  courses: [
    {
      class_id: 1, class_name: "Sem 3 A", teacher_name: "Ms Rao", source: "class", is_active: true,
      course: "Diploma in Computer Engineering", curriculum: "Polytechnic Kannur", academic_year: "3rd Semester",
      subjects: [{ id: 1, name: "Programming" }], counts, skills: { weak: 1, average: 2, strong: 3 },
    },
    {
      class_id: 2, class_name: "Maths B", teacher_name: "Mr Das", source: "class", is_active: false,
      course: "B.Sc Maths", curriculum: "Govt College", academic_year: "Semester 1",
      subjects: [], counts, skills: { weak: 0, average: 0, strong: 0 },
    },
  ],
};

beforeEach(() => vi.clearAllMocks());

describe("MyCourses", () => {
  it("shows enrolled courses and switches the active one", async () => {
    api.get.mockResolvedValue({ data: coursesPayload });
    api.post.mockResolvedValue({ data: { message: "B.Sc Maths is now your active course." } });
    render(<MemoryRouter><MyCourses /></MemoryRouter>);
    expect(await screen.findByText("Diploma in Computer Engineering")).toBeInTheDocument();
    expect(screen.getByText("Active course")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /switch to this course/i }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/api/v1/student/courses/2/activate"));
    expect(await screen.findByText(/now your active course/i)).toBeInTheDocument();
  });

  it("shows an empty state when not enrolled", async () => {
    api.get.mockResolvedValue({ data: { active_course: null, courses: [] } });
    render(<MemoryRouter><MyCourses /></MemoryRouter>);
    expect(await screen.findByText("No course yet")).toBeInTheDocument();
  });
});

describe("CourseVideos", () => {
  const video = {
    id: 9, title: "Arrays explained", subject: "Data Structures", topic: "Arrays", description: "Basics",
    provider: "youtube", video_id: "dQw4w9WgXcQ", added_by_name: "Ms Rao",
    embed_url: "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
    watch_url: "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  };

  it("student sees teacher videos and can play one inline", async () => {
    api.get.mockImplementation((url) => Promise.resolve(
      url === "/api/v1/videos"
        ? { data: { items: [video], subjects: ["Data Structures"] } }
        : { data: { course: "Diploma in Computer Engineering", semester: "3rd Semester" } }));
    render(<CourseVideos user={{ role: "student" }} />);
    expect(await screen.findByText("Arrays explained")).toBeInTheDocument();
    expect(screen.queryByText("Add a video")).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /play arrays explained/i }));
    expect(screen.getByTitle("Arrays explained")).toHaveAttribute("src", video.embed_url);
  });

  it("student with no videos sees an empty state and the YouTube search", async () => {
    api.get.mockImplementation((url) => Promise.resolve(
      url === "/api/v1/videos" ? { data: { items: [], subjects: [] } } : { data: { course: "B.Com" } }));
    render(<CourseVideos user={{ role: "student" }} />);
    expect(await screen.findByText("No videos added yet")).toBeInTheDocument();
    expect(screen.getByText("Search YouTube for a topic")).toBeInTheDocument();
  });

  it("teacher can add a video for one of their classes", async () => {
    api.get.mockImplementation((url) => Promise.resolve(
      url === "/api/v1/videos" ? { data: { items: [], subjects: [] } }
        : { data: [{ id: 5, name: "Sem 3 A", course: "Diploma", curriculum: "Kannur", academic_year: "3rd Semester" }] }));
    api.post.mockResolvedValue({ data: {} });
    render(<CourseVideos user={{ role: "teacher" }} />);
    await screen.findByText("Add a video");
    await userEvent.selectOptions(screen.getByRole("combobox"), "5");
    await userEvent.type(screen.getByPlaceholderText("Title"), "Intro");
    await userEvent.type(screen.getByPlaceholderText(/Video link/), "https://youtu.be/dQw4w9WgXcQ");
    await userEvent.type(screen.getByPlaceholderText("Subject"), "DS");
    await userEvent.click(screen.getByRole("button", { name: "Add video" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/api/v1/videos", expect.objectContaining({
      course: "Diploma", curriculum: "Kannur", academic_year: "3rd Semester", subject: "DS" })));
  });
});
