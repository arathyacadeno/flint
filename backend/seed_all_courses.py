"""
Idempotent seed script for all 9 registration courses:
Higher Secondary, B.A., B.Sc., B.Com., B.Tech / B.E., BCA, BBA, MBBS, Diploma.

Creates genuine, syllabus-aligned:
- Subjects, Topics, and Topic Quiz Questions
- Study Materials (notes & important questions)
- Approved & Published Mock Tests with questions
- Approved Previous Question Papers with questions & solutions
- Course Summaries with key points & 3-question rapid quizzes
- Curated Course Videos
- Additional Higher Studies Postgraduate Courses (e.g. MCA for BCA)

Course-wide records leave curriculum and academic_year as None so every student
enrolled in that course sees rich, non-empty content out of the box.
"""
import os
import sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Base, SessionLocal, engine
from models import (
    Course,
    CourseSummary,
    CourseVideo,
    Question,
    QuestionPaper,
    Student,
    StudyMaterial,
    Subject,
    Test,
    TestQuestion,
    Topic,
)


COURSE_PACKS = [
    {
        "course": "Higher Secondary",
        "subject": "Physics",
        "code": "HS-PHY",
        "topic1": "Laws of Motion",
        "topic2": "Electrostatics & Current",
        "exam_name": "Higher Secondary Board Exam",
        "video_title": "Newton's Laws of Motion - Complete Concept Revision",
        "video_url": "https://www.youtube.com/watch?v=kKKM8Y-u7ds",
        "video_id": "kKKM8Y-u7ds",
        "summary_overview": "Covers Newton's three laws of motion, inertia, linear momentum, impulse, and conservation of momentum with board-exam applications.",
        "summary_notes": "1. First Law defines inertia.\n2. Second Law: F = dp/dt = ma.\n3. Third Law: Action and reaction act on different bodies.\n4. Total momentum is conserved when net external force is zero.",
        "key_points": [
            "SI unit of force is Newton (kg*m/s^2).",
            "Impulse = Force * time = Change in momentum.",
            "Action and reaction never cancel each other because they act on different objects.",
        ],
        "material_content": (
            "# Laws of Motion (Higher Secondary Physics)\n\n"
            "## 1. Newton's First Law (Law of Inertia)\n"
            "A body continues in its state of rest or uniform motion in a straight line unless acted upon by an external unbalanced force.\n\n"
            "## 2. Newton's Second Law\n"
            "The rate of change of linear momentum is directly proportional to the applied force: **F = m * a**.\n\n"
            "## 3. Conservation of Linear Momentum\n"
            "If net external force is zero, total momentum of an isolated system remains constant: **m1*u1 + m2*u2 = m1*v1 + m2*v2**."
        ),
        "questions": [
            ("Which physical quantity is measured by the slope of a momentum-time graph?", ["Velocity", "Force", "Impulse", "Acceleration"], 1, "By Newton's second law, F = dp/dt, which is the slope of the momentum-time graph.", "easy"),
            ("A passenger leans forward when a moving bus stops suddenly due to:", ["Inertia of rest", "Inertia of motion", "Inertia of direction", "Gravitational pull"], 1, "The lower body stops with the bus while the upper body continues moving due to inertia of motion.", "easy"),
            ("What is the SI unit of impulse?", ["N/m", "N*s", "kg/s", "J/s"], 1, "Impulse = Force * time, so its SI unit is Newton-second (N*s).", "medium"),
            ("Action and reaction forces always act on:", ["The same body", "Two different bodies", "Only stationary bodies", "Perpendicular planes"], 1, "Newton's third law pairs always act simultaneously on two different interacting bodies.", "easy"),
        ],
    },
    {
        "course": "B.A.",
        "subject": "Microeconomics",
        "code": "BA-ECO101",
        "topic1": "Demand & Elasticity",
        "topic2": "Market Structures",
        "exam_name": "University B.A. Semester Exam",
        "video_title": "Law of Demand and Price Elasticity Explained",
        "video_url": "https://www.youtube.com/watch?v=QvGLcCTbq9o",
        "video_id": "QvGLcCTbq9o",
        "summary_overview": "Explains consumer demand curves, determinants of demand, price elasticity of demand, and comparison of perfect competition vs monopoly.",
        "summary_notes": "1. Law of demand shows inverse relation between price and quantity demanded (ceteris paribus).\n2. Price Elasticity Ed = (% change in Qd) / (% change in P).\n3. Perfect competition features price takers; monopoly has a single seller.",
        "key_points": [
            "Giffen goods are an exception to the law of demand.",
            "Elastic demand has |Ed| > 1; inelastic demand has |Ed| < 1.",
            "In perfect competition, Price = Marginal Revenue = Marginal Cost in long-run equilibrium.",
        ],
        "material_content": (
            "# Demand & Elasticity (B.A. Economics)\n\n"
            "## 1. Law of Demand\n"
            "Other things remaining constant (*ceteris paribus*), quantity demanded rises when price falls and falls when price rises.\n\n"
            "## 2. Price Elasticity of Demand\n"
            "**Ed = (% Change in Quantity Demanded) / (% Change in Price)**.\n"
            "- **Elastic (|Ed| > 1)**: Luxury goods.\n"
            "- **Inelastic (|Ed| < 1)**: Essential goods like salt and medicine."
        ),
        "questions": [
            ("When price rises and total expenditure on a good falls, demand is:", ["Unit elastic", "Relatively elastic", "Relatively inelastic", "Perfectly inelastic"], 1, "When price and total expenditure move in opposite directions, demand is elastic (|Ed| > 1).", "medium"),
            ("Which market structure has a single seller and high barriers to entry?", ["Perfect competition", "Monopolistic competition", "Monopoly", "Oligopoly"], 2, "A monopoly consists of a single seller with no close substitutes and strong entry barriers.", "easy"),
            ("A movement along the same demand curve is caused by a change in:", ["Consumer income", "Price of the good itself", "Price of substitutes", "Tastes and preferences"], 1, "Own-price changes cause movement along the demand curve; other factors shift the curve.", "easy"),
            ("Cross elasticity of demand for substitute goods is always:", ["Negative", "Zero", "Positive", "Infinite"], 2, "If the price of tea rises, demand for coffee (a substitute) rises, giving positive cross elasticity.", "medium"),
        ],
    },
    {
        "course": "B.Sc.",
        "subject": "Linear Algebra & Calculus",
        "code": "BSC-MAT101",
        "topic1": "Matrices & Eigenvalues",
        "topic2": "Differential Calculus",
        "exam_name": "B.Sc. University Semester Exam",
        "video_title": "Eigenvalues and Eigenvectors - Core Concepts",
        "video_url": "https://www.youtube.com/watch?v=PFDu9oVAE-g",
        "video_id": "PFDu9oVAE-g",
        "summary_overview": "Covers matrix rank, determinants, characteristic equations, eigenvalues, eigenvectors, and mean value theorems in calculus.",
        "summary_notes": "1. Characteristic equation: det(A - lambda*I) = 0.\n2. Sum of eigenvalues equals trace(A); product equals det(A).\n3. Cayley-Hamilton theorem: every square matrix satisfies its own characteristic equation.",
        "key_points": [
            "A square matrix A is invertible iff det(A) != 0.",
            "Sum of eigenvalues = Trace of matrix A.",
            "Product of eigenvalues = Determinant of matrix A.",
        ],
        "material_content": (
            "# Matrices & Eigenvalues (B.Sc. Mathematics)\n\n"
            "## 1. Eigenvalues & Eigenvectors\n"
            "For a square matrix **A**, a scalar **lambda** is an eigenvalue if **A*v = lambda*v** for a non-zero vector **v**.\n\n"
            "## 2. Key Properties\n"
            "- **Trace(A)** = sum of all eigenvalues.\n"
            "- **det(A)** = product of all eigenvalues.\n"
            "- Symmetric real matrices always have real eigenvalues."
        ),
        "questions": [
            ("The sum of the eigenvalues of a square matrix equals its:", ["Determinant", "Rank", "Trace", "Nullity"], 2, "The sum of the eigenvalues of any square matrix equals the sum of its main diagonal elements (trace).", "easy"),
            ("A square matrix A is singular if and only if:", ["det(A) = 0", "det(A) = 1", "Trace(A) = 0", "A is symmetric"], 0, "A matrix is singular (non-invertible) when its determinant is zero.", "easy"),
            ("By Cayley-Hamilton theorem, every square matrix satisfies:", ["A = A^T", "Its own characteristic equation", "A^2 = I", "det(A) = 1"], 1, "Cayley-Hamilton states that substituting the matrix A into its characteristic polynomial yields the zero matrix.", "medium"),
            ("Eigenvalues of a real symmetric matrix are always:", ["Purely imaginary", "Zero", "Real", "Negative"], 2, "Every real symmetric (Hermitian) matrix has strictly real eigenvalues.", "medium"),
        ],
    },
    {
        "course": "B.Com.",
        "subject": "Financial Accounting",
        "code": "BCOM-ACC101",
        "topic1": "Accounting Principles & Ledger",
        "topic2": "Final Accounts & Ratios",
        "exam_name": "B.Com. University Semester Exam",
        "video_title": "Golden Rules of Accounting and Double Entry System",
        "video_url": "https://www.youtube.com/watch?v=yYX4bvQSqbo",
        "video_id": "yYX4bvQSqbo",
        "summary_overview": "Covers GAAP accounting concepts, golden rules of debit and credit, trial balance, trading & P&L account, balance sheet, and liquidity ratios.",
        "summary_notes": "1. Accounting equation: Assets = Liabilities + Owner's Equity.\n2. Real A/c: Debit what comes in, Credit what goes out.\n3. Current Ratio = Current Assets / Current Liabilities (ideal 2:1).",
        "key_points": [
            "Matching principle pairs revenues with expenses of the same accounting period.",
            "Trial balance checks arithmetical accuracy of ledger postings.",
            "Closing stock is valued at cost or net realizable value, whichever is lower.",
        ],
        "material_content": (
            "# Accounting Principles & Final Accounts (B.Com.)\n\n"
            "## 1. The Accounting Equation\n"
            "**Assets = Liabilities + Capital**\n\n"
            "## 2. Golden Rules of Accounting\n"
            "- **Personal Account**: Debit the receiver, Credit the giver.\n"
            "- **Real Account**: Debit what comes in, Credit what goes out.\n"
            "- **Nominal Account**: Debit all expenses/losses, Credit all incomes/gains."
        ),
        "questions": [
            ("Which principle requires recording revenue and its related expenses in the same period?", ["Conservatism", "Matching principle", "Dual aspect", "Money measurement"], 1, "The matching principle matches expenses incurred to earn revenue within the same accounting period.", "easy"),
            ("Outstanding salary is classified as a:", ["Current asset", "Current liability", "Fixed asset", "Fictitious asset"], 1, "Outstanding salary is an unpaid expense owed within one year, making it a current liability.", "easy"),
            ("What is the formula for Current Ratio?", ["Current Assets / Current Liabilities", "Quick Assets / Total Assets", "Net Profit / Sales", "Debt / Equity"], 0, "Current Ratio measures short-term liquidity as Current Assets divided by Current Liabilities.", "easy"),
            ("Closing stock is valued at cost or market price, whichever is lower, due to:", ["Going concern", "Prudence / Conservatism", "Accrual concept", "Consistency"], 1, "The prudence (conservatism) convention anticipates no profits but provides for all possible losses.", "medium"),
        ],
    },
    {
        "course": "B.Tech / B.E.",
        "subject": "Data Structures & Algorithms",
        "code": "CS301",
        "topic1": "Stacks, Queues & Linked Lists",
        "topic2": "Trees, Graphs & Sorting",
        "exam_name": "B.Tech University Exam / GATE Prep",
        "video_title": "Data Structures Full Course - Stacks, Queues, Trees & Graphs",
        "video_url": "https://www.youtube.com/watch?v=RBSGKlAvoiM",
        "video_id": "RBSGKlAvoiM",
        "summary_overview": "Covers asymptotic complexity (Big-O), linear data structures (arrays, linked lists, stacks, queues), binary search trees, BFS/DFS, and sorting algorithms.",
        "summary_notes": "1. Stack is LIFO; Queue is FIFO.\n2. Binary Search runs in O(log n) on sorted arrays.\n3. Merge Sort guarantees O(n log n) in worst case; Quick Sort averages O(n log n).",
        "key_points": [
            "Inorder traversal of a Binary Search Tree gives elements in sorted order.",
            "BFS uses a Queue; DFS uses a Stack (or recursion).",
            "Hash table average lookup is O(1).",
        ],
        "material_content": (
            "# Data Structures & Algorithms (B.Tech / B.E.)\n\n"
            "## 1. Time Complexity Quick Reference\n"
            "- **Binary Search**: O(log n)\n"
            "- **Merge Sort**: O(n log n) worst case\n"
            "- **Quick Sort**: O(n log n) average, O(n^2) worst case\n\n"
            "## 2. Linear vs Non-Linear Structures\n"
            "- **Stack (LIFO)**: Used for recursion, expression evaluation, undo.\n"
            "- **Queue (FIFO)**: Used for BFS, CPU scheduling, buffers."
        ),
        "questions": [
            ("Which traversal of a Binary Search Tree (BST) outputs keys in sorted ascending order?", ["Preorder", "Inorder", "Postorder", "Level order"], 1, "Inorder traversal visits Left -> Root -> Right, producing sorted order in a BST.", "easy"),
            ("Which data structure is used by Breadth-First Search (BFS) on a graph?", ["Stack", "Queue", "Priority Queue only", "Disjoint Set"], 1, "BFS explores neighbors level by level using a FIFO Queue.", "easy"),
            ("What is the worst-case time complexity of Merge Sort on n elements?", ["O(n)", "O(n log n)", "O(n^2)", "O(log n)"], 1, "Merge Sort always divides the array in half and merges in linear time, giving O(n log n) worst case.", "medium"),
            ("Inserting at the head of a singly linked list takes:", ["O(1) time", "O(log n) time", "O(n) time", "O(n^2) time"], 0, "Updating the head pointer requires constant O(1) operations.", "easy"),
        ],
    },
    {
        "course": "BCA",
        "subject": "Computer Science",
        "code": "BCA101",
        "topic1": "Python Programming",
        "topic2": "Database Management Systems (SQL)",
        "exam_name": "BCA University Semester Exam",
        "video_title": "Python Programming & SQL Fundamentals for BCA",
        "video_url": "https://www.youtube.com/watch?v=_uQrJ0TkZlc",
        "video_id": "_uQrJ0TkZlc",
        "summary_overview": "Covers Python core syntax, mutable vs immutable data types, functions, file handling, and relational database normalization and SQL queries.",
        "summary_notes": "1. Python lists are mutable; tuples and strings are immutable.\n2. Functions are defined using `def`.\n3. SQL primary keys uniquely identify each row and cannot be NULL.",
        "key_points": [
            "Tuple is ordered and immutable; List is ordered and mutable.",
            "3NF removes transitive dependencies in relational schemas.",
            "INNER JOIN returns rows with matching keys in both tables.",
        ],
        "material_content": (
            "# Python Programming & SQL (BCA)\n\n"
            "## 1. Python Core Data Types\n"
            "- **List**: Ordered, mutable `[1, 2, 3]`\n"
            "- **Tuple**: Ordered, immutable `(1, 2, 3)`\n"
            "- **Dictionary**: Key-value pairs `{'course': 'BCA'}`\n\n"
            "## 2. SQL Essentials\n"
            "```sql\nSELECT name, course FROM students WHERE semester = '2026';\n```"
        ),
        "questions": [
            ("Which Python data type is ordered and immutable?", ["list", "tuple", "dict", "set"], 1, "Tuples are ordered sequences whose elements cannot be modified after creation.", "easy"),
            ("Which keyword defines a function in Python?", ["func", "def", "function", "define"], 1, "Python uses the `def` keyword to declare functions.", "easy"),
            ("Which SQL clause filters groups created by GROUP BY?", ["WHERE", "ORDER BY", "HAVING", "DISTINCT"], 2, "HAVING filters grouped aggregate results, whereas WHERE filters individual rows before grouping.", "medium"),
            ("A relation is in Third Normal Form (3NF) if it is in 2NF and has no:", ["Partial dependency", "Transitive dependency", "Primary key", "Foreign key"], 1, "3NF eliminates transitive dependencies of non-prime attributes on candidate keys.", "medium"),
        ],
    },
    {
        "course": "BBA",
        "subject": "Principles of Management",
        "code": "BBA101",
        "topic1": "Planning, Organizing & Leadership",
        "topic2": "Marketing Mix & Strategy",
        "exam_name": "BBA University Semester Exam",
        "video_title": "Principles of Management & Marketing Mix (4Ps)",
        "video_url": "https://www.youtube.com/watch?v=Mco66920c5c",
        "video_id": "Mco66920c5c",
        "summary_overview": "Covers Fayol's 14 principles of management, PODSCORB functions, Maslow's hierarchy of needs, SWOT analysis, and the 4Ps of marketing.",
        "summary_notes": "1. Management functions: Planning, Organizing, Staffing, Directing, Controlling.\n2. SWOT evaluates Strengths, Weaknesses, Opportunities, Threats.\n3. Marketing 4Ps: Product, Price, Place, Promotion.",
        "key_points": [
            "Unity of command means one subordinate receives orders from one superior.",
            "Maslow's hierarchy progresses from physiological needs up to self-actualization.",
            "SWOT separates internal factors (S, W) from external factors (O, T).",
        ],
        "material_content": (
            "# Principles of Management & Marketing (BBA)\n\n"
            "## 1. Core Functions of Management\n"
            "Planning -> Organizing -> Staffing -> Directing -> Controlling.\n\n"
            "## 2. Marketing Mix (4Ps)\n"
            "- **Product**: Features, quality, branding.\n"
            "- **Price**: Penetration, skimming, value-based pricing.\n"
            "- **Place**: Distribution channels.\n"
            "- **Promotion**: Advertising, PR, digital campaigns."
        ),
        "questions": [
            ("Which of the following is NOT one of the 4Ps of Marketing?", ["Product", "Price", "Profit", "Promotion"], 2, "The traditional 4Ps are Product, Price, Place, and Promotion.", "easy"),
            ("In SWOT analysis, Opportunities and Threats represent:", ["Internal factors", "External environment factors", "Financial ratios", "Employee KPIs"], 1, "Strengths and Weaknesses are internal; Opportunities and Threats come from the external environment.", "easy"),
            ("Unity of command states that an employee should receive orders from:", ["Multiple managers", "Only one superior", "Peers only", "The board directly"], 1, "Fayol's unity of command avoids confusion by giving each employee one direct supervisor.", "easy"),
            ("Which level sits at the top of Maslow's Hierarchy of Needs?", ["Safety needs", "Esteem needs", "Social belonging", "Self-actualization"], 3, "Self-actualization is the highest level in Maslow's motivation pyramid.", "medium"),
        ],
    },
    {
        "course": "MBBS",
        "subject": "Pharmacology",
        "code": "MBBS-PHM201",
        "topic1": "Pharmacokinetics & Pharmacodynamics",
        "topic2": "Autonomic Nervous System Drugs",
        "exam_name": "MBBS Second Professional / NEET-PG",
        "video_title": "Pharmacokinetics (ADME) & Half-Life High-Yield Review",
        "video_url": "https://www.youtube.com/watch?v=NKV5n3j3k3M",
        "video_id": "NKV5n3j3k3M",
        "summary_overview": "High-yield clinical pharmacology covering ADME, bioavailability, first-pass metabolism, zero-order vs first-order kinetics, and cholinergic/adrenergic drugs.",
        "summary_notes": "1. Bioavailability (F) is 100% for IV administration.\n2. First-order kinetics: constant fraction eliminated per unit time.\n3. Atropine is a competitive muscarinic antagonist.",
        "key_points": [
            "Steady state concentration is reached in 4 to 5 half-lives.",
            "Loading dose depends on Volume of Distribution (Vd).",
            "Maintenance dose depends on Clearance (CL).",
        ],
        "material_content": (
            "# Pharmacokinetics & ANS Drugs (MBBS)\n\n"
            "## 1. Key Equations\n"
            "- **Loading Dose** = (Target Cp * Vd) / F\n"
            "- **Maintenance Dose** = (Target Cp * CL) / F\n"
            "- **Steady State** is achieved in **4–5 half-lives**.\n\n"
            "## 2. First-Order vs Zero-Order Kinetics\n"
            "Zero-order (constant amount/time) applies to Phenytoin, Ethanol, and high-dose Aspirin."
        ),
        "questions": [
            ("How many half-lives are required to reach approximately 94–97% of steady-state plasma concentration?", ["1-2 half-lives", "4-5 half-lives", "8-10 half-lives", "12 half-lives"], 1, "Steady state is clinically reached after 4 to 5 half-lives during constant-rate dosing.", "easy"),
            ("Which parameter primarily determines the Loading Dose of a drug?", ["Clearance", "Volume of Distribution (Vd)", "Half-life", "Renal excretion rate"], 1, "Loading dose fills the volume of distribution to quickly reach target plasma concentration.", "medium"),
            ("Which drug follows zero-order elimination kinetics at therapeutic/high doses?", ["Amoxicillin", "Phenytoin", "Metformin", "Atenolol"], 1, "Phenytoin saturates metabolizing enzymes and exhibits zero-order kinetics.", "medium"),
            ("What is the bioavailability of a drug administered intravenously (IV)?", ["50%", "75%", "90%", "100%"], 3, "IV administration bypasses absorption and first-pass metabolism, giving 100% bioavailability.", "easy"),
        ],
    },
    {
        "course": "Diploma",
        "subject": "Computer Engineering & Workshop",
        "code": "DIP-301",
        "topic1": "Digital Electronics & Logic Gates",
        "topic2": "C Programming & Microcontrollers",
        "exam_name": "Polytechnic Diploma Semester Exam",
        "video_title": "Logic Gates, Boolean Algebra & Flip-Flops Explained",
        "video_url": "https://www.youtube.com/watch?v=gI-qXk7XojA",
        "video_id": "gI-qXk7XojA",
        "summary_overview": "Covers binary/hexadecimal number systems, universal gates (NAND, NOR), De Morgan's theorems, combinational circuits, and basic C pointers/arrays.",
        "summary_notes": "1. NAND and NOR are universal gates.\n2. De Morgan's Law: (A + B)' = A' . B'.\n3. A full adder adds 3 bits (A, B, Carry-in) and produces Sum and Carry-out.",
        "key_points": [
            "Any Boolean function can be built using only NAND gates or only NOR gates.",
            "2's complement represents signed negative numbers in digital systems.",
            "Flip-flops store 1 bit of binary data.",
        ],
        "material_content": (
            "# Digital Electronics & Logic Gates (Diploma)\n\n"
            "## 1. Universal Gates\n"
            "**NAND** and **NOR** are called universal gates because any basic gate (AND, OR, NOT) can be constructed from them.\n\n"
            "## 2. De Morgan's Theorems\n"
            "- **(A . B)' = A' + B'**\n"
            "- **(A + B)' = A' . B'**"
        ),
        "questions": [
            ("Which pair of logic gates are known as Universal Gates?", ["AND and OR", "XOR and XNOR", "NAND and NOR", "NOT and AND"], 2, "NAND and NOR gates can implement every other Boolean gate or circuit.", "easy"),
            ("According to De Morgan's theorem, (A + B)' is equal to:", ["A' + B'", "A' . B'", "A . B", "A + B'"], 1, "De Morgan's law converts the complement of a sum into the product of complements.", "easy"),
            ("How many bits of information can a single Flip-Flop store?", ["1 bit", "4 bits", "8 bits", "16 bits"], 0, "A flip-flop is a bistable sequential element that stores 1 bit.", "easy"),
            ("In C programming, the operator used to get the memory address of a variable is:", ["*", "&", "->", "%"], 1, "The ampersand (&) address-of operator returns the memory address of a variable.", "medium"),
        ],
    },
]


def _ensure_paper_pdf(rel_path: str, title: str, exam_name: str, subject: str, course: str, questions: list) -> str:
    uploads_dir = Path(os.getenv("STUDYMATCH_UPLOAD_DIR", Path(__file__).resolve().parent / "uploads"))
    pdf_path = uploads_dir / rel_path
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    if not pdf_path.exists():
        c = canvas.Canvas(str(pdf_path), pagesize=A4)
        width, height = A4
        y = height - 60
        c.setFont("Helvetica-Bold", 15)
        c.drawString(50, y, title)
        y -= 22
        c.setFont("Helvetica", 11)
        c.drawString(50, y, f"Course: {course}  |  Subject: {subject}  |  Exam: {exam_name}")
        y -= 18
        c.line(50, y, width - 50, y)
        y -= 28
        for idx, q in enumerate(questions, 1):
            if y < 120:
                c.showPage()
                y = height - 60
            c.setFont("Helvetica-Bold", 11)
            c.drawString(50, y, f"Q{idx}. {q[0][:95]}")
            y -= 18
            c.setFont("Helvetica", 10)
            for opt_idx, opt in enumerate(q[1]):
                label = chr(65 + opt_idx)
                c.drawString(70, y, f"{label}) {opt}")
                y -= 15
            y -= 10
        c.save()
    return rel_path


def seed_all():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        teacher = db.query(Student).filter(Student.role.in_(["teacher", "admin"])).first()
        teacher_id = teacher.id if teacher else 1

        for pack in COURSE_PACKS:
            course = pack["course"]
            subj_name = pack["subject"]

            # 1. Subject + Topics + Questions
            subj = (
                db.query(Subject)
                .filter(Subject.name == subj_name, Subject.course == course)
                .first()
            )
            if not subj:
                subj = Subject(
                    name=subj_name,
                    code=pack["code"],
                    description=pack["summary_overview"],
                    course=course,
                    curriculum=None,
                    academic_year=None,
                )
                db.add(subj)
                db.flush()

            t1 = (
                db.query(Topic)
                .filter(Topic.subject_id == subj.id, Topic.name == pack["topic1"])
                .first()
            )
            if not t1:
                t1 = Topic(
                    subject_id=subj.id,
                    name=pack["topic1"],
                    order_index=1,
                    description=f"Core concepts of {pack['topic1']} for {course}.",
                )
                db.add(t1)
                db.flush()

            t2 = (
                db.query(Topic)
                .filter(Topic.subject_id == subj.id, Topic.name == pack["topic2"])
                .first()
            )
            if not t2:
                t2 = Topic(
                    subject_id=subj.id,
                    name=pack["topic2"],
                    order_index=2,
                    description=f"Key syllabus module on {pack['topic2']} for {course}.",
                )
                db.add(t2)
                db.flush()

            if db.query(Question).filter(Question.topic_id == t1.id).count() == 0:
                for q_text, opts, ans, exp, diff in pack["questions"]:
                    db.add(
                        Question(
                            topic_id=t1.id,
                            question_text=q_text,
                            options=opts,
                            correct_answer=ans,
                            explanation=exp,
                            difficulty=diff,
                        )
                    )

            # 2. Study Material
            mat_title = f"{pack['topic1']} - Complete Study Notes"
            if not (
                db.query(StudyMaterial)
                .filter(StudyMaterial.title == mat_title, StudyMaterial.course == course)
                .first()
            ):
                db.add(
                    StudyMaterial(
                        title=mat_title,
                        subject=subj_name,
                        topic=pack["topic1"],
                        course=course,
                        curriculum=None,
                        academic_year=None,
                        material_type="notes",
                        difficulty_level="medium",
                        summary=pack["summary_overview"],
                        content=pack["material_content"],
                        uploaded_by=teacher_id,
                    )
                )

            # 3. Approved & Published Mock Test
            test_title = f"{course} Diagnostic Mock Test: {subj_name}"
            if not (
                db.query(Test)
                .filter(Test.title == test_title, Test.course == course)
                .first()
            ):
                test = Test(
                    title=test_title,
                    subject=subj_name,
                    course=course,
                    curriculum=None,
                    academic_year=None,
                    exam_name=pack["exam_name"],
                    duration_minutes=15,
                    total_marks=len(pack["questions"]) * 2,
                    is_adaptive=False,
                    is_published=True,
                    approval_status="approved",
                    created_by=teacher_id,
                )
                db.add(test)
                db.flush()
                for q_text, opts, ans, exp, diff in pack["questions"]:
                    db.add(
                        TestQuestion(
                            test_id=test.id,
                            question_text=q_text,
                            question_type="mcq",
                            options=opts,
                            correct_answer=str(ans),
                            explanation=exp,
                            topic=pack["topic1"],
                            difficulty=diff,
                            marks=2,
                        )
                    )

            # 4. Approved Previous Question Paper
            paper_title = f"{pack['exam_name']} - {subj_name} (2025)"
            rel_pdf = _ensure_paper_pdf(
                f"papers/{pack['code'].lower()}_2025.pdf",
                paper_title,
                pack["exam_name"],
                subj_name,
                course,
                pack["questions"],
            )
            existing_paper = (
                db.query(QuestionPaper)
                .filter(QuestionPaper.title == paper_title, QuestionPaper.course == course)
                .first()
            )
            if not existing_paper:
                qp_questions = [
                    {
                        "id": idx + 1,
                        "question_text": q[0],
                        "options": q[1],
                        "correct_answer": q[2],
                        "explanation": q[3],
                        "topic": pack["topic1"],
                    }
                    for idx, q in enumerate(pack["questions"])
                ]
                db.add(
                    QuestionPaper(
                        title=paper_title,
                        exam_name=pack["exam_name"],
                        subject=subj_name,
                        course=course,
                        curriculum=None,
                        academic_year=None,
                        year=2025,
                        topic_tags=[pack["topic1"], pack["topic2"]],
                        file_path=rel_pdf,
                        solutions=qp_questions,
                        source="teacher_uploaded",
                        approval_status="approved",
                        uploaded_by=teacher_id,
                    )
                )
            elif existing_paper.file_path != rel_pdf:
                existing_paper.file_path = rel_pdf

            # 5. Course Summary + 3-question rapid quiz
            sum_title = f"{subj_name}: {pack['topic1']} Rapid Revision"
            if not (
                db.query(CourseSummary)
                .filter(CourseSummary.title == sum_title, CourseSummary.course == course)
                .first()
            ):
                quiz_qs = [
                    {
                        "question": q[0],
                        "options": q[1],
                        "correct_option": q[2],
                        "explanation": q[3],
                    }
                    for q in pack["questions"][:3]
                ]
                db.add(
                    CourseSummary(
                        subject=subj_name,
                        course=course,
                        curriculum=None,
                        academic_year=None,
                        topic=pack["topic1"],
                        title=sum_title,
                        overview=pack["summary_overview"],
                        key_points=pack["key_points"],
                        quick_revision_notes=pack["summary_notes"],
                        quiz_questions=quiz_qs,
                    )
                )

            # 6. Course Video
            if not (
                db.query(CourseVideo)
                .filter(CourseVideo.title == pack["video_title"], CourseVideo.course == course)
                .first()
            ):
                db.add(
                    CourseVideo(
                        title=pack["video_title"],
                        subject=subj_name,
                        topic=pack["topic1"],
                        description=pack["summary_overview"],
                        url=pack["video_url"],
                        course=course,
                        curriculum=None,
                        academic_year=None,
                        added_by=teacher_id,
                    )
                )

        # Ensure MCA postgraduate course exists in Higher Studies Guidance for BCA students
        if not db.query(Course).filter(Course.title.ilike("MCA%")).first():
            db.add(
                Course(
                    title="MCA (Master of Computer Applications)",
                    stream="Computer Applications",
                    degree_level="Postgraduate",
                    duration_years=2.0,
                    eligibility="BCA or Bachelor's degree with Mathematics at 10+2 or graduation level (min 50%).",
                    exams=["NIMCET", "CUET-PG", "MAH-MCA-CET"],
                    fee_range="₹40,000 – ₹3,00,000 total",
                    skills_needed=["Computer Science", "Python Programming", "Algorithms"],
                    salary_range="₹6 – ₹18 LPA",
                    job_roles=["Software Engineer", "Full-Stack Developer", "Cloud Architect", "Data Engineer"],
                    scope="Premier postgraduate degree after BCA leading to senior software engineering and AI/cloud roles.",
                    top_colleges=["NIT Trichy", "NIT Surathkal", "University of Delhi", "JNU Delhi", "CUSAT"],
                )
            )

        db.commit()
        print("Seeded real course content for all 9 registration courses successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_all()
