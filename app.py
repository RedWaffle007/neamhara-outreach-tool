# app.py — run locally with: streamlit run app.py

import streamlit as st
from api import generate_messages, generate_reply
from sheets import (
    log_to_sheet, read_history,
    load_all_threads, save_thread, delete_thread, read_threads_history
)
from datetime import datetime

st.set_page_config(page_title='Neamhara Outreach', page_icon='🛰', layout='wide')
st.title('🛰  Neamhara Outreach Tool')

# Load API key from secrets
try:
    api_key = st.secrets['anthropic']['api_key']
except Exception:
    st.error('API key missing. Check .streamlit/secrets.toml')
    st.stop()

# ── Session state init ────────────────────────────────────────────────────────
# Threads are loaded from Google Sheets on first load so all team members
# share the same state. Any team member can resume any thread.
if 'threads' not in st.session_state:
    with st.spinner('Loading threads from Sheet...'):
        st.session_state.threads = load_all_threads()
if 'active_thread' not in st.session_state:
    st.session_state.active_thread = None

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header('Settings')
    team_member = st.text_input('Your name', placeholder='e.g. Alex')
    st.markdown('---')
    msg_type = st.selectbox(
        'Message type',
        options=['connection_note', 'follow_up'],
        format_func=lambda x: 'Connection Note (max 300 chars)'
                              if x == 'connection_note' else 'Follow-up Message'
    )
    st.markdown('---')
    st.markdown('**Active threads**')
    if st.session_state.threads:
        for name in list(st.session_state.threads.keys()):
            col_a, col_b = st.sidebar.columns([3, 1])
            col_a.markdown(f'• {name}')
            if col_b.button('✕', key=f'del_{name}', help=f'Close thread for {name}'):
                with st.spinner(f'Deleting thread for {name}...'):
                    delete_thread(name)
                del st.session_state.threads[name]
                if st.session_state.active_thread == name:
                    st.session_state.active_thread = None
                st.rerun()
    else:
        st.caption('No threads yet.')

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_gen, tab_threads, tab_history = st.tabs(['Generate', 'Conversation Threads', 'Team History'])

# ═════════════════════════════════════════════════════════════════════════════
# TAB 1 — GENERATE
# ═════════════════════════════════════════════════════════════════════════════
with tab_gen:
    col1, col2 = st.columns([3, 2])
    with col1:
        contact_name = st.text_input('Contact name', placeholder='Jane Smith')
        company      = st.text_input('Company',      placeholder='Airbus Defence')
        profile      = st.text_area('Paste LinkedIn profile', height=260,
                                    placeholder='Paste full profile text here...')
    with col2:
        st.markdown('**Tips**')
        st.caption('More profile text = better output.')
        st.caption('Connection note: under 300 chars, earn the connect.')
        st.caption('Follow-up: max 80 words, ask one question.')
        st.caption('After generating, open **Conversation Threads** tab to track replies.')

    if st.button('Generate Messages', type='primary', use_container_width=True):
        if not team_member.strip():
            st.warning('Enter your name in the sidebar.')
        elif len(profile.strip()) < 50:
            st.warning('Paste more profile text for better results.')
        else:
            with st.spinner('Generating...'):
                try:
                    variations = generate_messages(profile, msg_type, api_key)
                    limit = 300 if msg_type == 'connection_note' else None
                    for i, v in enumerate(variations, 1):
                        n = len(v)
                        st.markdown(f'#### Variation {i}')
                        st.text_area(f'Variation {i}', value=v, height=110,
                                     key=f'v{i}', label_visibility='collapsed')
                        if limit:
                            colour = 'green' if n <= 250 else 'orange' if n <= 300 else 'red'
                            st.markdown(f':{colour}[{n}/{limit} characters]')
                        else:
                            st.caption(f'{n} characters')

                    logged = log_to_sheet(team_member, contact_name,
                                          company, msg_type, variations)
                    if logged:
                        st.success('Logged to shared Sheet.')
                    else:
                        st.warning('Generated OK but Sheet log failed.')

                except ValueError as e:
                    st.error(f'Parsing error: {e}')
                except Exception as e:
                    st.error(f'Error: {e}')

    # ── Create thread button — always visible when contact name is filled ──
    if contact_name.strip():
        thread_key = contact_name.strip()
        if thread_key not in st.session_state.threads:
            st.markdown('---')
            if st.button(f'➕ Create conversation thread for {contact_name}',
                         key='create_thread_btn'):
                if not team_member.strip():
                    st.warning('Enter your name in the sidebar first.')
                else:
                    new_thread = {
                        'company': company.strip(),
                        'created_by': team_member.strip(),
                        'display': [],
                        'history': [],
                    }
                    with st.spinner('Saving thread to Sheet...'):
                        save_thread(thread_key, company.strip(),
                                    team_member.strip(), [])
                    st.session_state.threads[thread_key] = new_thread
                    st.session_state.active_thread = thread_key
                    st.rerun()
        else:
            st.info(f'Thread for **{contact_name}** already exists — see Conversation Threads tab.')

# ═════════════════════════════════════════════════════════════════════════════
# TAB 2 — CONVERSATION THREADS
# ═════════════════════════════════════════════════════════════════════════════
with tab_threads:
    st.subheader('Conversation Threads')
    st.caption(
        'All threads are saved to Google Sheets — any team member can resume '
        'any thread from any machine.'
    )

    # Refresh button — re-pulls threads from Sheet in case another team member updated
    if st.button('🔄 Refresh threads from Sheet', key='refresh_threads'):
        with st.spinner('Loading...'):
            st.session_state.threads = load_all_threads()
        st.rerun()

    if not st.session_state.threads:
        st.info(
            'No threads yet. Generate a message in the Generate tab, '
            'then click "Create conversation thread" for contacts who respond.'
        )
    else:
        thread_names = list(st.session_state.threads.keys())

        # Auto-select newly created thread
        default_idx = 0
        if (st.session_state.active_thread
                and st.session_state.active_thread in thread_names):
            default_idx = thread_names.index(st.session_state.active_thread)

        selected = st.selectbox('Select contact thread', thread_names, index=default_idx)
        st.session_state.active_thread = selected
        thread = st.session_state.threads[selected]

        st.markdown(f'**Contact:** {selected} @ {thread["company"] or "—"}  '
                    f'| Started by: {thread.get("created_by", "—")}')
        st.markdown('---')

        # ── Conversation history ──────────────────────────────────────────
        if thread['display']:
            st.markdown('**Conversation so far:**')
            for entry in thread['display']:
                ts = entry.get('timestamp', '')
                ts_label = f'<span style="font-size:0.75em;opacity:0.5"> {ts}</span>' if ts else ''
                if entry['role'] == 'target':
                    st.markdown(
                        f'<div style="background:#1e3a5f;padding:10px 14px;'
                        f'border-radius:8px;margin:6px 0;color:white;">'
                        f'<strong>👤 {selected}:</strong>{ts_label}<br>{entry["text"]}</div>',
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        f'<div style="background:#1a3a1a;padding:10px 14px;'
                        f'border-radius:8px;margin:6px 0;color:white;">'
                        f'<strong>✅ Sent (you):</strong>{ts_label}<br>{entry["text"]}</div>',
                        unsafe_allow_html=True
                    )
            st.markdown('---')

        # ── Paste target reply ────────────────────────────────────────────
        target_msg = st.text_area(
            "Paste their latest reply",
            height=120,
            placeholder="Paste what they sent you on LinkedIn...",
            key=f'target_msg_{selected}'
        )

        # ── Optional light instructions ───────────────────────────────────
        extra_instructions = st.text_area(
            "Adjust this reply (optional)",
            height=70,
            placeholder=(
                "e.g. 'Keep it under 40 words', 'Push for a call', "
                "'Warmer tone', 'Acknowledge they said no'..."
            ),
            key=f'instructions_{selected}'
        )

        generate_reply_btn = st.button(
            '💬 Generate Reply', type='primary',
            use_container_width=True, key=f'gen_reply_{selected}'
        )

        if generate_reply_btn:
            if not team_member.strip():
                st.warning('Enter your name in the sidebar.')
            elif not target_msg.strip():
                st.warning("Paste their message first.")
            else:
                with st.spinner('Generating...'):
                    try:
                        variations = generate_reply(
                            thread_history=thread['history'],
                            target_response=target_msg.strip(),
                            extra_instructions=extra_instructions,
                            api_key=api_key,
                        )
                        st.session_state[f'pending_variations_{selected}'] = variations
                        st.session_state[f'pending_target_msg_{selected}'] = target_msg.strip()

                        for i, v in enumerate(variations, 1):
                            st.markdown(f'#### Variation {i}')
                            st.text_area(f'Reply variation {i}', value=v, height=120,
                                         key=f'reply_v{i}_{selected}',
                                         label_visibility='collapsed')
                            st.caption(f'{len(v)} characters')

                    except ValueError as e:
                        st.error(f'Parsing error: {e}')
                    except Exception as e:
                        st.error(f'Error: {e}')

        # ── Mark as sent → saves full thread to Sheet ─────────────────────
        pending_variations = st.session_state.get(f'pending_variations_{selected}')
        pending_target_msg = st.session_state.get(f'pending_target_msg_{selected}')

        if pending_variations and pending_target_msg:
            st.markdown('**Mark which variation you sent:**')
            cols = st.columns(len(pending_variations))
            for idx, (col, v) in enumerate(zip(cols, pending_variations), 1):
                if col.button(f'✅ Sent Variation {idx}', key=f'sent_{selected}_v{idx}'):
                    now = datetime.now().strftime('%Y-%m-%d %H:%M')

                    # Update in-memory thread
                    thread['history'].append({
                        'role': 'user',
                        'content': pending_target_msg
                    })
                    thread['history'].append({
                        'role': 'assistant',
                        'content': v
                    })
                    thread['display'].append({
                        'role': 'target',
                        'text': pending_target_msg,
                        'timestamp': now
                    })
                    thread['display'].append({
                        'role': 'sent',
                        'text': v,
                        'timestamp': now
                    })

                    # Persist to Google Sheet
                    with st.spinner('Saving to Sheet...'):
                        save_thread(
                            selected,
                            thread['company'],
                            team_member.strip(),
                            thread['display']
                        )

                    del st.session_state[f'pending_variations_{selected}']
                    del st.session_state[f'pending_target_msg_{selected}']
                    st.success(f'Variation {idx} sent and saved to Sheet.')
                    st.rerun()

# ═════════════════════════════════════════════════════════════════════════════
# TAB 3 — TEAM HISTORY
# ═════════════════════════════════════════════════════════════════════════════
with tab_history:
    st.subheader('Team Outreach History')

    hist_tab1, hist_tab2 = st.tabs(['Outreach (notes & follow-ups)', 'Conversation Threads'])

    # ── Outreach history ──────────────────────────────────────────────────
    with hist_tab1:
        search = st.text_input('Search by name or company', key='search_outreach')
        with st.spinner('Loading...'):
            records = read_history(limit=100)
        if search:
            q = search.lower()
            records = [r for r in records
                       if q in str(r.get('Contact Name', '')).lower()
                       or q in str(r.get('Company', '')).lower()
                       or q in str(r.get('Generated By', '')).lower()]
        if not records:
            st.info('No outreach history yet.')
        else:
            st.caption(f'{len(records)} records')
            for r in records:
                label = (
                    f"{r.get('Generated By', '?')} → "
                    f"{r.get('Contact Name', '?')} @ {r.get('Company', '?')}"
                    f"  |  {r.get('Timestamp', '?')}  |  {r.get('Type', '?')}"
                )
                with st.expander(label):
                    for i in range(1, 3):
                        val = r.get(f'Variation {i}', '')
                        if val:
                            st.markdown(f'**Variation {i}:** {val}')

    # ── Thread history ────────────────────────────────────────────────────
    with hist_tab2:
        search2 = st.text_input('Search by name or company', key='search_threads')

        # Resume thread button
        st.caption('To resume a thread, click "Resume" — it will open in the Conversation Threads tab.')

        with st.spinner('Loading...'):
            thread_records = read_threads_history(limit=100)

        if search2:
            q2 = search2.lower()
            thread_records = [r for r in thread_records
                              if q2 in r.get('Contact Name', '').lower()
                              or q2 in r.get('Company', '').lower()
                              or q2 in r.get('Created By', '').lower()]

        if not thread_records:
            st.info('No thread history yet.')
        else:
            st.caption(f'{len(thread_records)} threads')
            for r in thread_records:
                name = r.get('Contact Name', '?')
                label = (
                    f"{name} @ {r.get('Company', '?')}"
                    f"  |  Started by {r.get('Created By', '?')}"
                    f"  |  Last updated {r.get('Last Updated', '?')}"
                )
                with st.expander(label):
                    display = r.get('display', [])
                    if not display:
                        st.caption('No messages yet.')
                    else:
                        for entry in display:
                            ts = entry.get('timestamp', '')
                            role_label = f'👤 {name}' if entry['role'] == 'target' else '✅ Sent'
                            st.markdown(
                                f'<div style="background:{"#1e3a5f" if entry["role"] == "target" else "#1a3a1a"};'
                                f'padding:8px 12px;border-radius:6px;margin:4px 0;">'
                                f'<strong>{role_label}</strong>'
                                f'{"  <span style=\'font-size:0.75em;opacity:0.5\'>" + ts + "</span>" if ts else ""}'
                                f'<br>{entry["text"]}</div>',
                                unsafe_allow_html=True
                            )

                    # Resume button — loads thread into active session
                    if st.button(f'▶ Resume thread for {name}', key=f'resume_{name}'):
                        if name not in st.session_state.threads:
                            # Reconstruct from display log
                            history = []
                            for entry in display:
                                if entry['role'] == 'target':
                                    history.append({
                                        'role': 'user',
                                        'content': entry["text"]
                                    })
                                elif entry['role'] == 'sent':
                                    history.append({
                                        'role': 'assistant',
                                        'content': entry['text']
                                    })
                            st.session_state.threads[name] = {
                                'company': r.get('Company', ''),
                                'created_by': r.get('Created By', ''),
                                'display': display,
                                'history': history,
                            }
                        st.session_state.active_thread = name
                        st.success(f'Thread for {name} loaded — go to Conversation Threads tab.')
                        st.rerun()