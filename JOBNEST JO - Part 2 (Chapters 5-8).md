# JOBNEST JO — Part 2 (Chapters 5–8)

Project Number: 1 Project for Advanced Software Engineering Course Supervised By: Prof. Amjad Hudaib

| Student\_ID | Student Name | Section | NO. |
| :---: | :---: | :---: | :---: |
| 0225496 | Layan Mosa Saleh | 1 | 12 |
| 0207686 | Rola Mustafa Mohammad Qoqazeh | 1 | 1 |
| 0222031 | Maryam Abaza | 1 | 6 |
| 0226073 | Ibrahim Ahmad Alhaj Abed | 1 | 14 |

Summer 2025/2026 Semester

---

## 5\. Project Implementation

### 5.1 The Programming Languages

Programming languages used to implement the website:

- **Front-End:** HTML, CSS, JavaScript, Bootstrap  
- **Back-End:** PHP  
- **Database:** MySQL  
- **AI Services:** Python  
- **APIs / Integration:** JavaScript / JSON

**Reasons for Selection:**

- **HTML, CSS, JS** — Standard technologies for modern web development.  
- **Bootstrap** — Fast and mobile-friendly UI design.  
- **PHP** — Widely supported, scalable, suitable for RESTful APIs.  
- **Python** — Powerful for data analysis and AI features like JobNest AI.  
- **MySQL** — Reliable and efficient for structured data.

Segments of the most important parts of the implementation are shown in the following figures:

- *\[Figure 39: HTML implementation 1\]*  
- *\[Figure 40: HTML implementation 2\]*  
- *\[Figure 41: HTML implementation 3\]*  
- *\[Figure 42: HTML implementation 4\]*  
- *\[Figure 43: HTML implementation 5\]*  
- *\[Figure 44: HTML implementation 6\]*  
- *\[Figure 45: HTML implementation 7\]*  
- *\[Figure 46: HTML implementation 8\]*  
- *\[Figure 47: HTML implementation 9\]*  
- *\[Figure 48: HTML implementation 10\]*  
- *\[Figure 49: CSS implementation\]*  
- *\[Figure 50: JS implementation\]*

---

## 6\. Project Testing

### 6.1 Test Cases

*Table 27: Test Cases*

| Test ID | Description | Expected Result | Priority | Status |
| :---: | :---: | :---: | :---: | :---: |
| TC-1 | User Registration (Student) | Account created; confirmation displayed. | High | Pass |
| TC-2 | User Registration (Employer) | Account created; verification email sent. | High | Pass |
| TC-3 | Secure Login | User redirected to homepage. | High | Pass |
| TC-4 | Login with Invalid Credentials | "Invalid credentials. Please try again." | High | Pass |
| TC-5 | Logout | Session ends; redirect to homepage. | Medium | Pass |
| TC-6 | Create Job Post (Employer) | Post saved and appears in dashboard. | High | Pass |
| TC-7 | Browse Jobs (Student) | Relevant listings displayed. | High | Pass |
| TC-8 | Apply for a Job | Application confirmation displayed. | High | Pass |
| TC-9 | Admin Approve Job Post | Status "Approved"; visible to users. | Medium | Pass |
| TC-10 | Admin Reject Job Post | Status "Rejected"; employer notified. | Medium | Pass |
| TC-11 | Personalized Job Suggestions | Listings match user profile. | High | Pass |
| TC-12 | Training Course Recommendations | Courses relevant to skill gaps listed. | Medium | Pass |
| TC-13 | Create Resume via Builder | Resume generated in PDF. | Medium | Pass |
| TC-14 | Skill Assessment Test | Results with improvement suggestions. | Medium | Pass |
| TC-15 | Password Encryption | Passwords hashed with bcrypt. | High | Pass |
| TC-16 | Load Testing (Homepage) | Load time ≤ 3 seconds. | High | Pass |
| TC-17 | HTTPS Compliance | All pages use HTTPS. | High | Pass |
| TC-18 | Mobile Responsiveness | Interface adapts without distortion. | Medium | Pass |
| TC-19 | Language Switch (Ar/En) | Text switches to Arabic. | Medium | Pass |

### 6.2 Testing Methodologies

- **Functional Testing** — Validated core features (registration, job posting, AI recommendations).  
- **Performance Testing** — Assessed server response time under load using JMeter.  
- **Security Testing** — Verified encryption and HTTPS compliance.  
- **Usability Testing** — Conducted user trials to evaluate interface intuitiveness.

---

## 7\. User Manual

*\[Figure 51: Home page (sign-up)\]* This screen allows users to create an account by entering their credentials. The form includes Full Name, Email, Password, and Confirm Password. A green "Sign Up" button and a link "Already have an account? Log in here" appear at the bottom.

*\[Figure 52: Home page (login)\]* Login form includes Email and Password fields. A "Remember Me" option keeps users signed in on the same device. "Forgot Password?" allows easy recovery.

*\[Figure 53: Reset password page\]*

*\[Figure 54: Create or update resume\]*

*\[Figure 55: Apply for a job\]* The JobNest JO system connects students/graduates with employers, helping users find jobs, apply, get recommendations, and access training programs.

*\[Figure 56: Application status\]*

*\[Figure 57: Post a new job\]*

*\[Figure 58: Review applicants\]*

*\[Figure 59: Send notification of acceptance or rejection\]* To accept or reject an application on JOBNEST, go to "Job Applications", review the candidate's details, then click "Approve" to accept or "Decline" to reject. A notification will be sent to the applicant.

*\[Figure 60: Recommend jobs via AI\]*

*\[Figure 61: Register for a training course\]* After logging in, go to the Training Courses section, browse available courses, and select the one you want to join. Click "Register", fill in the required details, submit, and wait for confirmation.

*\[Figure 62: Review job by supervisor\]*

*\[Figure 63: Delete account\]*

*\[Figure 64: Use Chat AI for advice\]*

*\[Figure 65: Share job via WhatsApp\]*

*\[Figure 66: Receive notification via email\]*

---

## 8\. References

Prof. Amjad Hudaib, Lecture Notes of Advanced Software Engineering Course, First Semester 2024/2025.

**Tools:**

- Visual Studio Code  
- Draw.io — [https://app.diagrams.net](https://app.diagrams.net)

**Appendix:**

- Questionnaire form — [https://docs.google.com/forms/d/e/1FAIpQLSfaUBzm6e9bBgjLXw6GumC5JnV4HWZgBzIJKgfeluGQiTMW\_Q/viewform?usp=header](https://docs.google.com/forms/d/e/1FAIpQLSfaUBzm6e9bBgjLXw6GumC5JnV4HWZgBzIJKgfeluGQiTMW_Q/viewform?usp=header)  
- Figma — [https://www.figma.com/proto/DYHa5AoQxIAFmPxVdwnXto/Book-Me?node-id=1](https://www.figma.com/proto/DYHa5AoQxIAFmPxVdwnXto/Book-Me?node-id=1)  
- Bayt.com — [https://www.bayt.com/ar/jordan/](https://www.bayt.com/ar/jordan/)  
- Akhtaboot — [https://www.akhtaboot.com/ar/jordan](https://www.akhtaboot.com/ar/jordan)  
- LinkedIn — [https://www.linkedin.com/feed/](https://www.linkedin.com/feed/)  
- Wazeftek 3enna — [https://www.jo-jobs.com/](https://www.jo-jobs.com/)

*— End of Part 2 —*  
