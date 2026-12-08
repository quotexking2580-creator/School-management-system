   already_exists = (
                (st.session_state.payments["Student"].astype(str).str.strip() == str(student["Name"]).strip())
                & (st.session_state.payments["Month"].astype(str).str.strip() == selected_month)
            ).any()

            if already_exists:
                st.session_state.pop("challan", None)
                st.warning("Challan pehle se bana hua hai")
            else:
                month_number = [
                    "January", "February", "March", "April", "May", "June",
                    "July", "August", "September", "October", "November", "December"
                ].index(month) + 1
                issue_date = date.today()
                due_date = date(int(year), month_number, 10)
                st.session_state.challan = {
                    "student": student.to_dict(), "month": month, "year": int(year),
                    "issue_date": issue_date, "due_date": due_date,
                    "tuition": tuition, "technology": technology, "exam": exam, "total": total
                }

                # Record challan issue date in payments.csv; Amount 0 means not yet paid.
                payment_row = pd.DataFrame(
                    [[student["Name"], selected_month, 0, issue_date.strftime("%Y-%m-%d")]],
                    columns=COLUMNS["payments"]
                )
                st.session_state.payments = pd.concat(
                    [st.session_state.payments, payment_row], ignore_index=True
                )
                save_data("payments", st.session_state.payments)
        challan = st.session_state.get("challan")
        if challan:
            s = challan["student"]
            st.markdown("---")
            st.markdown(f"### Fee Challan — {challan['month']} {challan['year']}")
            copies = st.columns(3)
            for col, copy_name in zip(copies, ["Bank Copy", "School Copy", "Student Copy"]):
                with col:
                    st.markdown(f"""
                    <div style="background:white;border:1px solid #cbd8e8;border-radius:10px;
                                padding:14px;min-height:330px;color:#183153;">
                      <h3 style="color:#1557a6;text-align:center;">EDUPULSE</h3>
                      <p style="text-align:center;font-weight:bold;">{copy_name}</p>
                      <hr>
                      <b>Student:</b> {s['Name']}<br>
                      <b>Father:</b> {s['Father Name']}<br>
                      <b>Class:</b> {s['Class']}<br>
                      <b>Roll No:</b> {s['Roll No']}<br>
                      <b>Month:</b> {challan['month']} {challan['year']}<br>
                      <b>Issue Date:</b> {challan['issue_date'].strftime('%d %B %Y').lstrip('0')}<br>
                      <b>Due Date:</b> {challan['due_date'].strftime('%d %B %Y').lstrip('0')}
                      <hr>
                      Tuition Fee: {money(challan['tuition'])}<br>
                      Technology Fee: {money(challan['technology'])}<br>
                      Exam Fee: {money(challan['exam'])}
                      <hr>
                      <h3>Total: {money(challan['total'])}</h3>
                      <br><br>Authorized Signature: __________
                    </div>
                    """, unsafe_allow_html=True)
            st.markdown("""
            <style>
            @media print {
              [data-testid="stSidebar"], header, footer, .stButton, [data-testid="stHeader"] {display:none !important;}
              .stApp {background:white !important;}
              @page { size: landscape; margin: 10mm; }
            }
            </style>
            """, unsafe_allow_html=True)
            if st.button("Print Challan"):
                st.components.v1.html(
                    "<script>window.parent.print();</script>", height=0
                )
        return 0
    return sum(float(row.iloc[0][c] or 0) for c in ["Tuition Fee", "Technology Fee", "Exam Fee"])

st.title(page)
st.caption("Manage your school from one simple, professional dashboard.")

if page == "Dashboard":
    st.markdown(f"**Aaj ki Tareekh: {date.today().strftime('%d %B %Y').lstrip('0')}**")
    collected = pd.to_numeric(payments["Amount"], errors="coerce").fillna(0).sum() if not payments.empty else 0
    baqaya = sum(fee_for_class(c) for c in students["Class"]) - collected
    metrics = [
        ("Total Students", len(students)),
        ("Total Teachers", len(teachers)),
        ("Total Fees Collected", money(collected)),
        ("Total Baqaya", money(max(baqaya, 0))),
    ]
    cols = st.columns(4)
    for col, (label, value) in zip(cols, metrics):
        with col:
            st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div>'
                        f'<div class="metric-value">{value}</div></div>', unsafe_allow_html=True)
    st.subheader("School Overview")
    left, right = st.columns(2)
    with left:
        st.markdown("**Students by Class**")
        if students.empty:
            st.info("Abhi koi student add nahi hua.")
        else:
            counts = students["Class"].value_counts().sort_index()
            st.bar_chart(counts)
    with right:
        st.markdown("**Recent Students**")
        st.dataframe(students.tail(5), use_container_width=True, hide_index=True)

elif page == "Teachers":
    st.subheader("Add New Teacher")
    with st.form("teacher_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Teacher Name")
        department = c2.selectbox("Department", ["Science", "Maths", "English"])
        salary = c1.number_input("Salary (Rs.)", min_value=0, step=500)
        phone = c2.text_input("Phone")
        submitted = st.form_submit_button("Add Teacher")
    if submitted:
        if not name.strip() or not phone.strip():
            st.error("Name aur Phone zaroor fill karein.")
        else:
            new = pd.DataFrame([[name.strip(), department, salary, phone.strip()]], columns=COLUMNS["teachers"])
            st.session_state.teachers = pd.concat([teachers, new], ignore_index=True)
            save_data("teachers", st.session_state.teachers)
            st.success("Teacher successfully add ho gaya.")
            st.rerun()
    st.subheader("All Teachers")
    if teachers.empty:
        st.info("Teachers list abhi empty hai.")
    else:
        st.dataframe(teachers, use_container_width=True, hide_index=True)
        options = [f"{i} — {row['Name']}" for i, row in teachers.iterrows()]
        selected = st.selectbox("Delete Teacher", options, key="delete_teacher")
        if st.button("Delete Selected Teacher"):
            index = int(selected.split(" — ", 1)[0])
            st.session_state.teachers = teachers.drop(index).reset_index(drop=True)
            save_data("teachers", st.session_state.teachers)
            st.success("Teacher delete ho gaya.")
            st.rerun()

elif page == "Students":
    st.subheader("Add New Student")
    with st.form("student_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Student Name")
        father = c2.text_input("Father Name")
        class_name = c1.selectbox("Class", [f"Class {i}" for i in range(1, 9)])
        roll = c2.text_input("Roll No")
        phone = c1.text_input("Parent Phone")
        submitted = st.form_submit_button("Add Student")
    if submitted:
        if not all([name.strip(), father.strip(), roll.strip(), phone.strip()]):
            st.error("Tamam student details fill karein.")
        else:
            new = pd.DataFrame([[name.strip(), father.strip(), class_name, roll.strip(), phone.strip()]],
                               columns=COLUMNS["students"])
            st.session_state.students = pd.concat([students, new], ignore_index=True)
            save_data("students", st.session_state.students)
            st.success("Student successfully add ho gaya.")
            st.rerun()
    st.subheader("Student Records")
    selected_class = st.selectbox("Filter by Class", ["All Classes"] + [f"Class {i}" for i in range(1, 9)])
    view = students if selected_class == "All Classes" else students[students["Class"] == selected_class]
    st.dataframe(view, use_container_width=True, hide_index=True)

elif page == "Parents":
    st.subheader("Add Parent / Guardian")
    with st.form("parent_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Parent Name")
        cnic = c2.text_input("CNIC")
        phone = c1.text_input("Phone")
        student_names = students["Name"].astype(str).tolist()
        linked = c2.selectbox("Linked Student Name", student_names) if student_names else c2.text_input("Linked Student Name")
        submitted = st.form_submit_button("Add Parent")
    if submitted:
        if not name.strip() or not cnic.strip() or not phone.strip() or not str(linked).strip():
            st.error("Tamam parent details fill karein.")
        else:
            new = pd.DataFrame([[name.strip(), cnic.strip(), phone.strip(), linked]],
                               columns=COLUMNS["parents"])
            st.session_state.parents = pd.concat([parents, new], ignore_index=True)
            save_data("parents", st.session_state.parents)
            st.success("Parent successfully add ho gaya.")
            st.rerun()
    st.subheader("Parent Records")
    st.dataframe(parents, use_container_width=True, hide_index=True)

elif page == "Fee Structure":
    st.subheader("Set Class-wise Fees")
    st.caption("Har class ki monthly tuition, technology aur exam fee update karein.")
    edited = st.data_editor(
        fees, use_container_width=True, hide_index=True, num_rows="fixed",
        column_config={
            "Class": st.column_config.TextColumn(disabled=True),
            "Tuition Fee": st.column_config.NumberColumn(min_value=0, step=100),
            "Technology Fee": st.column_config.NumberColumn(min_value=0, step=100),
            "Exam Fee": st.column_config.NumberColumn(min_value=0, step=100),
        },
    )
    if st.button("Save Fee Structure"):
        st.session_state.fees = edited
        save_data("fees", edited)
        st.success("Fee structure save ho gaya.")

elif page == "Monthly Challan":
    st.subheader("Generate Monthly Fee Challan")
    if students.empty:
        st.warning("Challan banane se pehle Students page par student add karein.")
    else:
        student_labels = [
            f"{row['Name']} | {row['Class']} | Roll {row['Roll No']}"
            for _, row in students.iterrows()
        ]
        selected_label = st.selectbox("Select Student", student_labels)
        selected_index = student_labels.index(selected_label)
        student = students.iloc[selected_index]
        month = st.selectbox("Select Month", [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ])
        year = st.number_input("Year", min_value=2020, max_value=2100, value=date.today().year)
        fee_row = fees[fees["Class"] == student["Class"]]
        tuition = float(fee_row.iloc[0]["Tuition Fee"] or 0) if not fee_row.empty else 0
        technology = float(fee_row.iloc[0]["Technology Fee"] or 0) if not fee_row.empty else 0
        exam = float(fee_row.iloc[0]["Exam Fee"] or 0) if not fee_row.empty else 0
        total = tuition + technology + exam
        st.markdown(f"**Total Payable: {money(total)}**")
        if st.button("Generate Challan"):
            selected_month = f"{month} {int(year)}"
            already_exists = (
                (st.session_state.payments["Student"].astype(str).str.strip() == str(student["Name"]).strip())
                & (st.session_state.payments["Month"].astype(str).str.strip() == selected_month)
            ).any()

            if already_exists:
                st.session_state.pop("challan", None)
                st.warning("Challan pehle se bana hua hai")
            else:
                month_number = [
                    "January", "February", "March", "April", "May", "June",
                    "July", "August", "September", "October", "November", "December"
                ].index(month) + 1
                issue_date = date.today()
                due_date = date(int(year), month_number, 10)
                st.session_state.challan = {
                    "student": student.to_dict(), "month": month, "year": int(year),
                    "issue_date": issue_date, "due_date": due_date,
                    "tuition": tuition, "technology": technology, "exam": exam, "total": total
                }

                # Record challan issue date in payments.csv; Amount 0 means not yet paid.
                payment_row = pd.DataFrame(
                    [[student["Name"], selected_month, 0, issue_date.strftime("%Y-%m-%d")]],
                    columns=COLUMNS["payments"]
                )
                st.session_state.payments = pd.concat(
                    [st.session_state.payments, payment_row], ignore_index=True
                )
                save_data("payments", st.session_state.payments)
        challan = st.session_state.get("challan")
        if challan:
            s = challan["student"]
            st.markdown("---")
            st.markdown(f"### Fee Challan — {challan['month']} {challan['year']}")
            copies = st.columns(3)
            for col, copy_name in zip(copies, ["Bank Copy", "School Copy", "Student Copy"]):
                with col:
                    st.markdown(f"""
                    <div style="background:white;border:1px solid #cbd8e8;border-radius:10px;
                                padding:14px;min-height:330px;color:#183153;">
                      <h3 style="color:#1557a6;text-align:center;">EDUPULSE</h3>
                      <p style="text-align:center;font-weight:bold;">{copy_name}</p>
                      <hr>
                      <b>Student:</b> {s['Name']}<br>
                      <b>Father:</b> {s['Father Name']}<br>
                      <b>Class:</b> {s['Class']}<br>
                      <b>Roll No:</b> {s['Roll No']}<br>
                      <b>Month:</b> {challan['month']} {challan['year']}<br>
                      <b>Issue Date:</b> {challan['issue_date'].strftime('%d %B %Y').lstrip('0')}<br>
                      <b>Due Date:</b> {challan['due_date'].strftime('%d %B %Y').lstrip('0')}
                      <hr>
                      Tuition Fee: {money(challan['tuition'])}<br>
                      Technology Fee: {money(challan['technology'])}<br>
                      Exam Fee: {money(challan['exam'])}
                      <hr>
                      <h3>Total: {money(challan['total'])}</h3>
                      <br><br>Authorized Signature: __________
                    </div>
                    """, unsafe_allow_html=True)
            st.markdown("""
            <style>
            @media print {
              [data-testid="stSidebar"], header, footer, .stButton, [data-testid="stHeader"] {display:none !important;}
              .stApp {background:white !important;}
              @page { size: landscape; margin: 10mm; }
            }
            </style>
            """, unsafe_allow_html=True)
            if st.button("Print Challan"):
                st.components.v1.html(
                    "<script>window.parent.print();</script>", height=0
            )
