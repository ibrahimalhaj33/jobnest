# JOBNEST JO — Part 1 (Chapters 1–4)

Project Number: 1 Project for Advanced Software Engineering Course Supervised By: Prof. Amjad Hudaib

| Student\_ID | Student Name | Section | NO. |
| :---: | :---: | :---: | :---: |
| 0225496 | Layan Mosa Saleh | 1 | 12 |
| 0207686 | Rola Mustafa Mohammad Qoqazeh | 1 | 1 |
| 0222031 | Maryam Abaza | 1 | 6 |
| 0226073 | Ibrahim Ahmad Alhaj Abed | 1 | 14 |

Summer 2025/2026 Semester

---

## 1\. Introduction

### 1.1 Project Overview

A smart platform that connects students and graduates with employers, facilitating access to suitable training and employment opportunities. The platform leverages data analysis through artificial intelligence to evaluate users' skills, interests, and experiences, providing personalized recommendations for jobs and training courses that align with their career path. Additionally, the platform will offer interactive tools to enhance resumes and prepare for job interviews, all within a secure environment that saves time, effort, and money.

### 1.2 Main Objective

- Developing an intelligent and user-friendly platform that connects students and graduates with training and employment opportunities.  
- The platform facilitates communication between students or graduates and companies, allowing for inquiries and scheduling appointments.  
- The platform leverages artificial intelligence to analyze career paths and user interests, providing recommendations related to jobs and training courses.  
- JobNest provides tools to enhance and develop skills, prepare for the job market, create resumes, and prepare for interviews.

### 1.3 Motivation

Finding suitable training and job opportunities can be a daunting task for students and graduates, while sourcing qualified candidates can be equally challenging for employers. Our goal is to bridge this gap by providing a smart and accessible platform that simplifies the job-seeking process for candidates and streamlines the recruitment process for companies.

### 1.4 Constraints

- **Performance Constraints:** The system must handle a high volume of users simultaneously, ensuring smooth operation under heavy traffic.  
- **Usability Constraints:** The platform must be user-friendly and accessible, even for non-tech-savvy users.  
- **Security Constraints:** Robust security measures must protect personal data from unauthorized access.  
- **Compatibility Constraints:** The system must be compatible with desktops, tablets, and smartphones.  
- **AI Constraints:** AI features must provide accurate, unbiased, reliable suggestions while respecting privacy.  
- **Maintenance Constraints:** The platform must be designed for easy maintenance and scalable architecture.  
- **Scalability Constraints:** The system should allow for future expansion and integration with additional markets.

### 1.5 Similar Projects

- **LinkedIn** ([https://www.linkedin.com/feed/](https://www.linkedin.com/feed/)) — Professional networking platform; lacks AI-powered recommendations tailored for students and fresh graduates.  
- **Bayt.com** ([https://www.bayt.com/ar/jordan/](https://www.bayt.com/ar/jordan/)) — Middle East job portal without smart AI-based career guidance.  
- **Akhtaboot** ([https://www.akhtaboot.com/ar/jordan](https://www.akhtaboot.com/ar/jordan)) — Job database, resume-building tools, career advice.  
- **Wazeftek 3enna** ([https://www.jo-jobs.com/](https://www.jo-jobs.com/)) — Job searching, resume building, and courses.

### 1.6 Project Organization

- **Chapter 2:** Feasibility study, schedule, required hardware and software.  
- **Chapter 3:** Stakeholders, data gathering, requirements, and architecture design.  
- **Chapter 4:** System design including context diagram, use case, and sequence diagrams.  
- **Chapter 5:** Key code segments.  
- **Chapter 6:** Test cases, results, and testing methodologies.  
- **Chapter 7:** User manual.  
- **Chapter 8:** References.

---

## 2\. Project Management

### 2.1 Feasibility Study

**1\. Technical Feasibility** The system uses HTML, CSS, and JavaScript for the front-end, Bootstrap for responsive design, and MySQL for data management.

**2\. Economic Feasibility**

*Table 1: Employee costs*

| Employee | Cost per hour | Hours | Total cost |
| :---: | :---: | :---: | :---: |
| 2 Programmers | 22 JD | 82 | 1804 JD |
| 1 Database Analyst | 15 JD | 25 | 375 JD |
| 1 UI/UX Designer | 13 JD | 26 | 338 JD |

*Table 2: Hardware and Software costs*

| Hardware/Software | Quantity | Cost |
| :---: | :---: | :---: |
| Computer | 1 | 700 JD |
| DBMS Software | 1 | 250 JD |
| Server | 1 | 600 JD |
| Miscellaneous (e.g. QR scanner) | 1 | 175 JD |
| **Total** |  | **1725 JD** |

Total Development Costs \= 2517 \+ 1725 \= **4242 JD**

*Table 3: Operating costs*

| Name | Cost per Year |
| :---: | :---: |
| Hosting server | 600 JD |
| Domain name | 20 JD |
| System update and development | 200 JD |
| **Total** | **820 JD** |

**3\. Operational Feasibility** Designed based on UI/UX principles and HCI concepts, ensuring ease of use for all target user groups.

**4\. Legal Feasibility** Complies with applicable data protection and digital service regulations. Uses licensed or open-source tools; user data is handled securely.

### 2.2 The Needed Hardware and Software

*Table 4: Needed HW & SW*

| HD/SW | Description | Quantity | Unit Price (JD) | Total | Note |
| :---: | :---: | :---: | :---: | :---: | :---: |
| HD1 | Laptop/PC | 4 | 300 | 1200 | Development and testing |
| HD2 | Network Cables | 2 | 10 | 20 |  |
| HD3 | Router | 1 | 500 | 500 |  |
| HD4 | QR Code Scanner | 1 | 200 | 200 | Scanning applications and IDs |
| SW1 | Development Tools | 1 | 0 | 0 |  |
| SW2 | Programming Languages | 4 | 0 | 0 | HTML, CSS, JS, Bootstrap |
| SW3 | Web Server | 1 | 0 | 0 |  |
| SW4 | Database Server | 1 | 0 | 0 | MySQL |
| SW5 | Browser | 1 | 0 | 0 |  |
| SW6 | Operating System | 2 | 150 | 300 |  |

**Total Estimated Cost: 2220 JD**

### 2.3 The Schedule and Estimated Time

*Table 5: Project schedule*

| Task ID | Description | Duration (WD) | Dependency | Responsible |
| :---: | :---: | :---: | :---: | :---: |
| T1 | Data gathering and project planning | 4 | — | All Staff |
| T2 | Feasibility study | 3 | T1 | Layan |
| T3 | Analyzing system requirements | 6 | T1, T2 | Maryam |
| T4 | System Design | 8 | T3 | Maryam, Rola |
| T5 | System implementation | 18 | T3, T4 | Layan |
| T6 | Testing | 5 | T5 | Ibrahim |
| T7 | Operation and user manual | 3 | T5, T6 | Maryam |
| T8 | Deployment and launch | 2 | T7 | All Staff |

**Estimated Time \= 4 \+ 3 \+ 6 \+ 8 \+ 18 \+ 5 \+ 3 \+ 2 \= 49 days**

*\[Figure 1: PERT Diagram — insert here\]*

---

## 3\. Data Gathering Techniques

### 3.1 Stakeholders

*Table 6: Stakeholders*

| ID | Stakeholders | Note |
| :---: | :---: | :---: |
| 1 | User (Student/Graduate) |  |
| 2 | Employer |  |
| 3 | Administrator |  |
| 4 | Training Provider |  |
| 5 | Development Team |  |

### 3.2 Questionnaires

*\[Figures 2–11: Questionnaire results, Questions 1–10\]*

### 3.3 Functional Requirements

*Table 7: Functional requirements*

| ID | Requirement | Description | Stakeholder | Priority |
| :---: | :---: | :---: | :---: | :---: |
| FR1 | User Registration | Users can create accounts. | All Users | High |
| FR2 | Secure Login | Login securely via email/password. | All Users | High |
| FR3 | Profile Management | Manage personal/academic info. | Students, Graduates | High |
| FR4 | Job Posting | Employers create job postings. | Employers | High |
| FR5 | Browse Job Listings | View available opportunities. | Students, Graduates | High |
| FR6 | Search Engine | Search by title, location, keyword. | Students, Graduates | High |
| FR7 | Apply for Jobs | Apply directly on the platform. | Students, Graduates | High |
| FR8 | Resume Builder | Guided CV builder. | Students, Graduates | Medium |
| FR9 | Skill Assessment | Evaluate and enhance skills. | Students, Graduates | Medium |
| FR10 | Training Program Access | Access training programs. | Students, Graduates | Medium |
| FR11 | Recommended Opportunities | Suggests jobs/training based on profile. | Students, Graduates | High |
| FR12 | Favorite Listings | Save preferred jobs/courses. | Students, Graduates | Low |
| FR13 | Employer Dashboard | Manage posts and applicants. | Employers | High |
| FR14 | Admin Panel | Manage users and content. | Admin | High |
| FR15 | Post Approval/Moderation | Approve or reject job posts. | Admin | Medium |
| FR16 | Notifications | Alerts about matches and updates. | All Users | Medium |
| FR17 | Messaging | In-platform messaging. | Students, Employers | Medium |
| FR18 | Delete Account | Delete accounts. | All Users, Admin | Medium |
| FR19 | Share Opportunities | Share job/training via social media. | Students, Graduates | Low |
| FR20 | Contact Support | Submit issues and inquiries. | All Users | Low |
| FR21 | JobNest AI Career Assistant | Virtual assistant for advice, CV, interviews. | Students, Graduates | Medium |
| FR22 | Interview Feedback | Rate interview experiences. | Students, Graduates | Low |
| FR23 | LinkedIn/GitHub Integration | Import external profile data. | Students, Graduates | Medium |
| FR24 | Usage Analytics & Reports | Stats on interactions and applications. | Employers, Admin | Medium |
| FR25 | Live Video Interviews | Schedule and conduct interviews. | Employers, Students | High |
| FR26 | Multi-language Support | Multiple interface languages. | All Users | Medium |
| FR27 | Candidate Rating by Employers | Rate applicants. | Employers | Medium |
| FR28 | Real-time Job Alerts | Real-time alerts for new opportunities. | Students, Graduates | High |
| FR29 | External Training Integration | Coursera, Udemy connections. | Students, Graduates | Medium |
| FR30 | Download CV as PDF | Export resume in PDF. | Students, Graduates | Medium |
| FR31 | Company Profile Pages | Public company profiles. | Employers, Students | Medium |
| FR32 | Feedback on Job Rejection | Rejection feedback to applicants. | Employers, Students | Medium |
| FR33 | Job Alerts via Email/SMS | Notifications via email/SMS. | Students, Graduates | High |
| FR34 | Custom Resume Templates | Multiple CV templates. | Students, Graduates | Medium |

### 3.4 Non-Functional Requirements

*Table 8: Non-functional requirements*

| ID | Category | Requirement | Priority |
| :---: | :---: | :---: | :---: |
| NFQ1 | Performance | 95% of requests respond in \<2s peak; homepage loads \<3s. | High |
| NFQ2 | Dependability | Failure rate \<2% monthly; auto-recovery; uptime ≥99%. | High |
| NFQ3 | Security | HTTPS everywhere; bcrypt password storage; consent-based data use. | High |
| NFQ4 | Usability | No training required; UX/HCI standards; Arabic & English switch. | Medium |
| NFQ5 | Operational & Environmental | Modern browsers; phones/tablets/PCs; scalable regionally. | Medium |
| NFQ6 | Maintainability | Structured code; minor features in \<4h; internal docs. | Medium |

### 3.5 Domain Requirements

*Table 9: Domain requirements*

| DR-ID | Requirement | Description | Note |
| :---: | :---: | :---: | :---: |
| DR1 | Job Matching Logic | How matches are determined from profile & preferences. | Core algorithm |
| DR2 | Eligibility Rules | Criteria for who can apply. | Correct targeting |
| DR3 | Training-Job Mapping | Maps training to job sectors/roles. | Improves suggestions |
| DR4 | Profile Weighting | Weights attributes during recommendation. | Scoring/ranking |
| DR5 | Application Lifecycle Rules | Status transitions (applied, reviewed, accepted). | Workflow |
| DR6 | Job Post Verification | Posts reviewed before publishing. | Prevents fraud |
| DR7 | Age & Qualification Validation | Verifies minimum criteria. | Legal matching |

### 3.6 System Analysis and Grouping

*Table 10: System Functional Grouping*

| Group | Description | Included FRs |
| :---: | :---: | :---: |
| G1: User Management | User accounts and profiles. | FR1, FR2, FR3, FR18 |
| G2: Job Management | Posting, editing, deleting, viewing jobs. | FR4, FR5, FR6, FR7, FR19, FR27, FR28, FR32, FR33 |
| G3: AI Recommendation | Intelligent job/training suggestions. | FR11, FR21, FR22, FR34 |
| G4: Training Management | Displays and enrollment in programs. | FR9, FR10, FR29 |
| G5: Application Management | Applications and their statuses. | FR7, FR24, FR25, FR31 |
| G6: Admin & Moderation | Admin content and user management. | FR14, FR15 |
| G7: Notification System | Alerts and notifications. | FR16, FR33 |
| G8: Communication Tools | Messaging between users. | FR17, FR25 |
| G9: General Platform Features | Support, CV, multilingual UI. | FR8, FR20, FR23, FR26, FR30, FR34 |
| G10: Employer Services | Company profiles and reviews. | FR13, FR31 |

### 3.7 Architecture Design

*\[Figure 12: Architecture Design — insert here\]*

---

## 4\. Data Project Design

### 4.1 Class Diagram

*\[Figure 13: Class diagram — insert here\]*

### 4.2 Context Diagram

- *\[Figure 14: Student/Graduate\]*  
- *\[Figure 15: Employer\]*  
- *\[Figure 16: Admin\]*  
- *\[Figure 17: Training Provider & External API\]*

### 4.3 Use Case Diagrams

- *\[Figure 18: Student Interaction\]*  
- *\[Figure 19: Employer Interaction\]*  
- *\[Figure 20: Admin Role\]*  
- *\[Figure 21: Training Provider\]*  
- *\[Figure 22: Development Team\]*

### 4.4 User Sequence Diagrams

*\[Figure 23: Register a new account\]*

*Table 11: Register a new account*

|  |  |
| :---: | :---: |
| **Register a new account** |  |
| Actors | User |
| Description | User enters registration details to create a new account. |
| Data | Registration input data sent to backend server. |
| Stimulus | User clicks the "Register" button. |
| Response | If user exists → error; otherwise store and confirm. |

*\[Figure 24: Login\]*

*Table 12: Login*

|  |  |
| :---: | :---: |
| **Login** |  |
| Actors | User |
| Description | User enters username and password. |
| Data | Username, Password |
| Stimulus | User wants to log in. |
| Response | Open homepage, access account. |

*\[Figure 25: Reset password\]*

*Table 13: Reset password*

|  |  |
| :---: | :---: |
| **Reset password** |  |
| Actors | User, System |
| Description | User clicks "Forgot Password"; system verifies email and sends reset link. |
| Data | Email address, reset token. |
| Stimulus | User clicks "Forgot Password", enters email, clicks reset link. |
| Response | Validate, send reset link, redirect to reset page. |

*\[Figure 26: Create or update resume\]*

*Table 14: Create or update resume*

|  |  |
| :---: | :---: |
| **Create or update resume** |  |
| Actors | User, System |
| Description | User accesses builder; existing resume loads for edit or blank template opens. |
| Data | Resume information, User ID. |
| Stimulus | User opens builder and enters/updates details. |
| Response | Fetch existing, allow edit/create, store, confirm. |

*\[Figure 27: Apply for a job\]*

*Table 15: Apply for a job*

|  |  |
| :---: | :---: |
| **Apply for a job** |  |
| Actors | User, System, Employer |
| Description | User selects a job, system verifies eligibility, stores application, notifies employer. |
| Data | Job listing, user profile, application status. |
| Stimulus | User browses, selects, submits. |
| Response | Verify, save, notify, update status. |

*\[Figure 28: View application status\]*

*Table 16: View application status*

|  |  |
| :---: | :---: |
| **View application status** |  |
| Actors | User, Employer |
| Description | User views status; system retrieves and displays current state. |
| Data | Application ID, User ID, Status. |
| Stimulus | User opens page; employer updates status. |
| Response | Retrieve, display, notify, allow feedback. |

*\[Figure 29: Post a new job\]*

*Table 17: Post a new job*

|  |  |
| :---: | :---: |
| **Post a new job** |  |
| Actors | Employer, System, Database, Job Board |
| Description | Employer submits job details; system validates, stores, publishes. |
| Data | Title, description, skills, salary, employer ID. |
| Stimulus | Employer opens form, enters details, submits. |
| Response | Validate, store, publish, confirm. |

*\[Figure 30: Review applicants\]*

*Table 18: Review applicants*

|  |  |
| :---: | :---: |
| **Review applicants** |  |
| Actors | Employer, System, Database |
| Description | Employer accesses dashboard, reviews and approves/rejects candidates. |
| Data | Applicant profiles, application status. |
| Stimulus | Employer opens dashboard, selects, marks decision. |
| Response | Retrieve list, display, update status. |

*\[Figure 31: Send notification of acceptance or rejection\]*

*Table 19: Send notification of acceptance or rejection*

|  |  |
| :---: | :---: |
| **Send notification of acceptance or rejection** |  |
| Actors | Employer, System, Database, User, Notification Service |
| Description | Employer decides; system updates status and notifies the user. |
| Data | Applicant profile, status, notification message. |
| Stimulus | Employer reviews and decides. |
| Response | Update, notify, allow feedback on rejection. |

*\[Figure 32: Recommend jobs via AI\]*

*Table 20: Recommend jobs via AI*

|  |  |
| :---: | :---: |
| **Recommend jobs via AI** |  |
| Actors | Users, AI system, Database |
| Description | Request recommendations; AI processes user data and job listings. |
| Data | User profile, skills, preferences, job listings. |
| Stimulus | Clicks "Recommend job". |
| Response | AI suggests personalized jobs. |

*\[Figure 33: Register for a training course\]*

*Table 21: Register for a training course*

|  |  |
| :---: | :---: |
| **Register for a training course** |  |
| Actors | User, System, Database |
| Description | User registers; system stores enrollment. |
| Data | Course selection, user data, course details. |
| Stimulus | Clicks "register" on course. |
| Response | Confirm registration, store, send confirmation. |

*\[Figure 34: Review job by supervisor\]*

*Table 22: Review job by supervisor*

|  |  |
| :---: | :---: |
| **Review job by supervisor** |  |
| Actors | Supervisor, System, Database |
| Description | Supervisor reviews job and provides feedback. |
| Data | Job posting, review data, feedback. |
| Stimulus | Open job review page. |
| Response | Fetch details, store feedback, confirm. |

*\[Figure 35: Delete account\]*

*Table 23: Delete account*

|  |  |
| :---: | :---: |
| **Delete account** |  |
| Actors | User, System, Database |
| Description | User requests deletion; system removes data. |
| Data | Account details, user ID, settings. |
| Stimulus | Clicks "delete account". |
| Response | Confirm, remove data, send confirmation. |

*\[Figure 36: Use Chat AI for advice\]*

*Table 24: Use Chat AI for advice*

|  |  |
| :---: | :---: |
| **Use Chat AI for advice** |  |
| Actors | User, AI system, Database |
| Description | User requests advice; AI generates response. |
| Data | Query, knowledge base, user interactions. |
| Stimulus | Enters query. |
| Response | AI provides response using model and knowledge base. |

*\[Figure 37: Share job via WhatsApp\]*

*Table 25: Share job via WhatsApp*

|  |  |
| :---: | :---: |
| **Share job via WhatsApp** |  |
| Actors | User, System, WhatsApp API |
| Description | User shares job via WhatsApp; system handles sending. |
| Data | Job details, recipient info, job link. |
| Stimulus | Clicks "share via WhatsApp". |
| Response | WhatsApp opens with pre-filled job details. |

*\[Figure 38: Receive notification via email\]*

*Table 26: Receive notification via email*

|  |  |
| :---: | :---: |
| **Receive notification via email** |  |
| Actors | User, System, Email server |
| Description | System sends email notifications on updates. |
| Data | Job details, recipient info, metadata. |
| Stimulus | System detects new updates. |
| Response | Email is sent and delivered to the user. |

*— End of Part 1 —*  
