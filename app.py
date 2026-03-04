# app.py — run locally with: streamlit run app.py

import streamlit as st
from api import generate_messages, generate_reply
from sheets import log_to_sheet, log_reply_to_sheet, read_history

st.set_page_config(page_title='Neamhara Outreach', page_icon='🛰', layout='wide')
st.title('🛰  Neamhara Outreach Tool')

# Load API key from secrets
try:
    api_key = st.secrets['anthropic']['api_key']
except Exception:
    st.error('API key missing. Check .streamlit/secrets.toml')
    st.stop()

# ── Session state init ────────────────────────────────────────────────────────
# threads: dict keyed by contact_name -> {
#     'company': str,
#     'profile': str,
#     'history': list[dict]   <- LLM message history for continuity
#     'display': list[dict]   <- human-readable log {role, text}
# }
if 'threads' not in st.session_state:
    st.session_state.threads = {}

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
            col_a, col_b = st.columns([3, 1])
            col_a.markdown(f'• {name}')
            if col_b.button('✕', key=f'del_{name}', help=f'Close thread for {name}'):
                del st.session_state.threads[name]
                st.rerun()
    else:
        st.caption('No threads yet.')

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_gen, tab_threads, tab_history = st.tabs(['Generate', 'Conversation Threads', 'Team History'])

# ═════════════════════════════════════════════════════════════════════════════
# TAB 1 — GENERATE (connection note / follow-up)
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
                        st.text_area('', value=v, height=110,
                                     key=f'v{i}', label_visibility='collapsed')
                        if limit:
                            colour = 'green' if n <= 250 else 'orange' if n <= 300 else 'red'
                            st.markdown(f':{colour}[{n}/{limit} characters]')
                        else:
                            st.caption(f'{n} characters')

                    # ── Offer to create a thread for this contact ─────────────
                    if contact_name.strip():
                        thread_key = contact_name.strip()
                        if thread_key not in st.session_state.threads:
                            st.markdown('---')
                            if st.button(
                                f'➕ Create conversation thread for {contact_name}',
                                key='create_thread_btn'
                            ):
                                st.session_state.threads[thread_key] = {
                                    'company': company.strip(),
                                    'profile': profile.strip(),
                                    'history': [],
                                    'display': [],
                                }
                                st.success(f'Thread created for {contact_name}. Go to the Conversation Threads tab.')
                        else:
                            st.info(f'Thread for {contact_name} already exists — see Conversation Threads tab.')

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

# ═════════════════════════════════════════════════════════════════════════════
# TAB 2 — CONVERSATION THREADS
# ═════════════════════════════════════════════════════════════════════════════
with tab_threads:
    st.subheader('Conversation Threads')
    st.caption(
        'Use this tab for contacts who have replied. Paste their message, '
        'optionally add instructions, and get 2 reply variations.'
    )

    if not st.session_state.threads:
        st.info(
            'No threads yet. Generate a message in the Generate tab, '
            'then click "Create conversation thread" for contacts who respond.'
        )
    else:
        thread_names = list(st.session_state.threads.keys())
        selected = st.selectbox('Select contact thread', thread_names)
        thread = st.session_state.threads[selected]

        st.markdown(f'**Contact:** {selected} @ {thread["company"] or "—"}')
        st.markdown('---')

        # ── Display conversation history ──────────────────────────────────
        if thread['display']:
            st.markdown('**Conversation so far:**')
            for entry in thread['display']:
                if entry['role'] == 'target':
                    st.markdown(
                        f'<div style="background:#1e3a5f;padding:10px 14px;'
                        f'border-radius:8px;margin:6px 0;">'
                        f'<strong>👤 {selected}:</strong><br>{entry["text"]}</div>',
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        f'<div style="background:#1a3a1a;padding:10px 14px;'
                        f'border-radius:8px;margin:6px 0;">'
                        f'<strong>✅ Sent (you):</strong><br>{entry["text"]}</div>',
                        unsafe_allow_html=True
                    )
            st.markdown('---')

        # ── Paste target's latest response ────────────────────────────────
        target_msg = st.text_area(
            "Paste their latest reply here",
            height=130,
            placeholder="Paste what they sent you on LinkedIn...",
            key=f'target_msg_{selected}'
        )

        # ── Optional user instructions for this reply ─────────────────────
        extra_instructions = st.text_area(
            "Your instructions for this reply (optional)",
            height=80,
            placeholder=(
                "e.g. 'Be warmer this time', 'Push for a call', "
                "'They mentioned budget constraints — acknowledge that'..."
            ),
            key=f'instructions_{selected}'
        )

        col_gen, col_mark = st.columns([2, 1])
        generate_reply_btn = col_gen.button(
            '💬 Generate Reply', type='primary',
            use_container_width=True, key=f'gen_reply_{selected}'
        )

        if generate_reply_btn:
            if not team_member.strip():
                st.warning('Enter your name in the sidebar.')
            elif not target_msg.strip():
                st.warning('Paste the target\'s message first.')
            else:
                with st.spinner('Generating reply...'):
                    try:
                        variations = generate_reply(
                            thread_history=thread['history'],
                            target_response=target_msg.strip(),
                            extra_instructions=extra_instructions,
                            api_key=api_key,
                        )

                        # Store in session state for "mark as sent" buttons
                        st.session_state[f'pending_variations_{selected}'] = variations
                        st.session_state[f'pending_target_msg_{selected}'] = target_msg.strip()

                        for i, v in enumerate(variations, 1):
                            st.markdown(f'#### Variation {i}')
                            st.text_area(
                                '', value=v, height=120,
                                key=f'reply_v{i}_{selected}',
                                label_visibility='collapsed'
                            )
                            st.caption(f'{len(v)} characters')

                        logged = log_reply_to_sheet(
                            team_member, selected, thread['company'],
                            target_msg.strip(), variations
                        )
                        if not logged:
                            st.warning('Generated OK but Sheet log failed.')

                    except ValueError as e:
                        st.error(f'Parsing error: {e}')
                    except Exception as e:
                        st.error(f'Error: {e}')

        # ── Mark a variation as sent → advances the thread ───────────────
        pending_variations = st.session_state.get(f'pending_variations_{selected}')
        pending_target_msg = st.session_state.get(f'pending_target_msg_{selected}')

        if pending_variations and pending_target_msg:
            st.markdown('**Mark which variation you sent:**')
            cols = st.columns(len(pending_variations))
            for idx, (col, v) in enumerate(zip(cols, pending_variations), 1):
                if col.button(f'✅ Sent Variation {idx}', key=f'sent_{selected}_v{idx}'):
                    # Append target message + chosen reply to thread history
                    thread['history'].append({
                        'role': 'user',
                        'content': f'Target replied: "{pending_target_msg}"'
                    })
                    thread['history'].append({
                        'role': 'assistant',
                        'content': v
                    })
                    thread['display'].append({'role': 'target', 'text': pending_target_msg})
                    thread['display'].append({'role': 'sent', 'text': v})

                    # Clear pending state
                    del st.session_state[f'pending_variations_{selected}']
                    del st.session_state[f'pending_target_msg_{selected}']
                    st.success(f'Variation {idx} logged as sent. Thread updated.')
                    st.rerun()

# ═════════════════════════════════════════════════════════════════════════════
# TAB 3 — TEAM HISTORY
# ═════════════════════════════════════════════════════════════════════════════
with tab_history:
    st.subheader('Team Outreach History')
    search = st.text_input('Search by name or company')
    with st.spinner('Loading from Sheet...'):
        records = read_history(limit=100)
    if search:
        q = search.lower()
        records = [r for r in records
                   if q in str(r.get('Contact Name', '')).lower()
                   or q in str(r.get('Company', '')).lower()
                   or q in str(r.get('Generated By', '')).lower()]
    if not records:
        st.info('No history yet.')
    else:
        st.caption(f'{len(records)} records')
        for r in records:
            label = (
                f"{r.get('Generated By', '?')} -> "
                f"{r.get('Contact Name', '?')} @ {r.get('Company', '?')}"
                f"  |  {r.get('Timestamp', '?')}"
            )
            with st.expander(label):
                for i in range(1, 3):
                    val = r.get(f'Variation {i}', '')
                    if val:
                        st.markdown(f'**Variation {i}:** {val}')