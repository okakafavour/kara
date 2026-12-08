
import re
from rich.console import Console


console = Console()


class RuleParser:
    """
    Fast rule-based parser for simple commands.

    Converts natural-language commands into
    structured tasks containing:

    - intent
    - entities

    Supported command categories:
    - System status
    - Workspace management
    - Project management
    - Desktop applications
    - Website navigation
    - Memory
    """

    def __init__(self):
        console.log(
            "[green]Rule Parser initialized[/green]"
        )

    def parse(self, command: str) -> dict:

        if not isinstance(command, str) or not command.strip():
            return {
                "intent": "unknown",
                "entities": {},
            }

        original = command.strip()
        command = original.lower().strip()

        # Remove trailing punctuation.
        normalized = original.rstrip("?!., ").strip()
        match_text = normalized.lower()

        # =========================================
        # REMOVE POLITE PREFIXES
        # =========================================

        polite_prefixes = (
            "could you please ",
            "would you please ",
            "can you please ",
            "could you ",
            "would you ",
            "can you ",
            "please ",
        )

        for prefix in polite_prefixes:
            if match_text.startswith(prefix):
                normalized = normalized[len(prefix):].strip()
                match_text = match_text[len(prefix):].strip()
                break

        
        
        spotify_track_pattern = re.fullmatch(
            r"(?:please\s+)?play\s+(.+?)\s+by\s+(.+)",
            match_text,
            re.IGNORECASE,
        )

        if spotify_track_pattern:
            original_track_pattern = re.fullmatch(
                r"(?:please\s+)?play\s+(.+?)\s+by\s+(.+)",
                normalized,
                re.IGNORECASE,
            )

            song = original_track_pattern.group(1).strip()
            artist = original_track_pattern.group(2).strip()

            return {
                "intent": "spotify_play_track",
                "entities": {
                    "query": f"{song} by {artist}",
                    "song": song,
                    "artist": artist,
                },
            }

        
        # =========================================
        # SPOTIFY PLAYBACK CONTROL
        # =========================================

        spotify_patterns = [
            (
                r"(?:play|resume|continue)(?:\s+playing)?"
                r"\s+(?:my\s+)?(?:music|spotify)",
                "spotify_play",
            ),
            (
                r"(?:pause|stop)(?:\s+(?:my\s+)?"
                r"(?:music|spotify|the music))?",
                "spotify_pause",
            ),
            (
                r"(?:continue\s+playing|resume)"
                r"(?:\s+(?:my\s+)?music)?",
                "spotify_play",
            ),
            (
                r"(?:skip|next)(?:\s+(?:this\s+)?"
                r"(?:song|track))?",
                "spotify_next",
            ),
            (
                r"play\s+the\s+next\s+(?:song|track)",
                "spotify_next",
            ),
            (
                r"(?:previous|prev)(?:\s+(?:song|track))?",
                "spotify_previous",
            ),
            (
                r"play\s+the\s+previous\s+(?:song|track)",
                "spotify_previous",
            ),
            (
                r"(?:go\s+back\s+(?:a\s+)?"
                r"(?:song|track)|back\s+one\s+track)",
                "spotify_previous",
            ),
            (
                r"(?:(?:tell\s+me)\s+)?"
                r"(?:what(?:'s|\s+is)?\s+)?"
                r"(?:the\s+)?(?:current(?:ly)?\s+)?"
                r"(?:song|track)\s+(?:is\s+)?playing",
                "spotify_now_playing",
            ),
            (
                r"what\s+am\s+i\s+listening\s+to",
                "spotify_now_playing",
            ),
            (
                r"(?:tell\s+me\s+)?what\s+is\s+currently\s+playing",
                "spotify_now_playing",
            ),
            (
                r"what\s+is\s+playing",
                "spotify_now_playing",
            ),
            (
                r"what\s+song\s+is\s+playing",
                "spotify_now_playing",
            ),
        ]

        for pattern, intent in spotify_patterns:
            if re.fullmatch(pattern, match_text, re.IGNORECASE):
                return {
                    "intent": intent,
                    "entities": {},
                }

        
        # =========================================
        # PLATFORM-SPECIFIC SEARCH
        # =========================================

        # Examples:
        # search for A Fated Heart on YouTube
        # find Python tutorials on YouTube
        # search YouTube for Java concurrency
        # search Google for Java concurrency

        platform_pattern = re.fullmatch(
            r"(?:search(?:\s+for)?|find(?:\s+me)?|look\s+for)"
            r"\s+(.+?)\s+on\s+(youtube|google|bing|duckduckgo)",
            normalized,
            re.IGNORECASE,
        )

        reverse_platform_pattern = re.fullmatch(
            r"(?:search|find)\s+"
            r"(youtube|google|bing|duckduckgo)\s+for\s+(.+)",
            normalized,
            re.IGNORECASE,
        )

        if platform_pattern:
            query = platform_pattern.group(1).strip().strip("\"'")
            engine = platform_pattern.group(2).lower()

            return {
                "intent": "browser_search",
                "entities": {
                    "query": query,
                    "engine": engine,
                },
            }

        if reverse_platform_pattern:
            engine = reverse_platform_pattern.group(1).lower()
            query = reverse_platform_pattern.group(2).strip().strip("\"'")

            return {
                "intent": "browser_search",
                "entities": {
                    "query": query,
                    "engine": engine,
                },
            }
        
        # =========================================
        # RESEARCH
        # =========================================

        research_prefixes = (
            "research ",
            "investigate ",
            "find out ",
            "look into ",
        )

        for prefix in research_prefixes:

            if match_text.startswith(prefix):

                query = original

                if query:
                    return {
                        "intent": "research_search",
                        "entities": {
                            "query": query,
                        },
                    }

        # Explicit comparison research.
        if match_text.startswith("compare "):

            query = normalized[len("compare "):].strip()

            if query:
                return {
                    "intent": "research_search",
                    "entities": {
                        "query": normalized,
                    },
                }

        # =========================================
        # SYSTEM DIAGNOSIS
        # =========================================

        diagnosis_questions = [
            "diagnose my laptop",
            "diagnose my system",
            "system diagnosis",
            "system health",
            "check my system health",
            "check system health",
            "what is wrong with my laptop",
            "what is wrong with my system",
            "analyze my system",
            "analyze my laptop",
            "analyze system health",
            "check my laptop health",
        ]

        if any(text in match_text for text in diagnosis_questions):
            return {
                "intent": "system_diagnosis",
                "entities": {},
            }

        # =========================================
        # BATTERY STATUS
        # =========================================

        battery_questions = [
            "what's my battery",
            "what is my battery",
            "battery percentage",
            "battery level",
            "battery status",
            "how much battery",
        ]

        if any(text in match_text for text in battery_questions):
            return {
                "intent": "battery_status",
                "entities": {},
            }


        # =========================================
        # TEMPERATURE STATUS
        # =========================================

        temperature_questions = [
            "cpu temperature",
            "processor temperature",
            "laptop temperature",
            "system temperature",
            "hardware temperature",
            "temperature status",
            "check temperature",
            "show temperature",
        ]

        if any(text in match_text for text in temperature_questions):
            return {
                "intent": "temperature_status",
                "entities": {},
            }

        # =========================================
        # SWAP STATUS
        # =========================================

        swap_questions = [
            "swap usage",
            "swap memory",
            "memory swap",
            "check swap",
            "show swap",
        ]

        if any(text in match_text for text in swap_questions):
            return {
                "intent": "swap_status",
                "entities": {},
            }

        # =========================================
        # PROCESS STATUS
        # =========================================

        process_questions = [
            "top cpu processes",
            "top memory processes",
            "resource heavy processes",
            "processes using the most ram",
            "processes are using the most ram",
            "processes using the most memory",
            "cpu consuming processes",
            "memory consuming processes",
            "running processes",
            "process status",
        ]

        if any(text in match_text for text in process_questions):
            return {
                "intent": "process_status",
                "entities": {},
            }

        # =========================================
        # CPU STATUS
        # =========================================

        cpu_questions = [
            "cpu usage",
            "cpu status",
            "processor usage",
            "how much cpu",
        ]

        if any(text in match_text for text in cpu_questions):
            return {
                "intent": "cpu_status",
                "entities": {},
            }

        # =========================================
        # MEMORY STATUS
        # =========================================

        memory_questions = [
            "memory usage",
            "ram usage",
            "memory status",
            "how much memory",
            "how much ram",
        ]

        if any(text in match_text for text in memory_questions):
            return {
                "intent": "memory_status",
                "entities": {},
            }

        # =========================================
        # DISK STATUS
        # =========================================

        disk_questions = [
            "disk usage",
            "disk space",
            "storage usage",
            "storage left",
            "free space",
        ]

        if any(text in match_text for text in disk_questions):
            return {
                "intent": "disk_status",
                "entities": {},
            }

        # =========================================
        # START WORKSPACE
        # =========================================

        workspace_commands = [
            "start work",
            "start workspace",
            "start backend development",
            "open my workspace",
            "begin work",
        ]

        if match_text in workspace_commands:
            return {
                "intent": "start_workspace",
                "entities": {
                    "workspace": "Backend Development",
                },
            }


        # =========================================
        # OPEN PROJECT IN EDITOR
        # =========================================

        open_project_match = re.fullmatch(
            r"open\s+(?:my\s+)?(.+?)\s+project"
            r"(?:\s+in\s+(.+))?",
            normalized,
            re.IGNORECASE,
        )

        if open_project_match:
            project = open_project_match.group(1).strip()
            editor = open_project_match.group(2)

            return {
                "intent": "open_project",
                "entities": {
                    "project": project,
                    "editor": editor.strip() if editor else "code",
                },
            }

        # =========================================
        # CURRENT PROJECT
        # =========================================

        current_project_questions = [
            "what am i working on",
            "what am i currently working on",
            "what project am i working on",
            "what project am i currently working on",
            "which project am i working on",
            "which project am i currently working on",
            "what's my current project",
            "what is my current project",
            "what is the current project",
            "what project am i on",
            "which project am i on",
            "current project",
            "active project",
            "what am i working on right now",
        ]

        if match_text in current_project_questions:
            return {
                "intent": "current_project",
                "entities": {},
            }
            

        # =========================================
        # PROJECT COMMANDS
        # =========================================

        project_prefixes = [
            "continue ",
            "resume ",
            "work on ",
            "switch to ",
        ]

        for prefix in project_prefixes:
            if match_text.startswith(prefix):

                project = normalized[len(prefix):].strip()

                if project:
                    return {
                        "intent": "continue_project",
                        "entities": {
                            "project": project,
                        },
                    }

        # =========================================
        # OPEN PROJECT
        # =========================================

        if (
            match_text.startswith("open ")
            and match_text.endswith(" project")
        ):
            project = normalized[5:-8].strip()

            if project:
                return {
                    "intent": "continue_project",
                    "entities": {
                        "project": project,
                    },
                }

        # General project commands.
        if (
            "project" in match_text
            and any(
                word in match_text
                for word in ["open", "continue", "resume"]
            )
        ):
            return {
                "intent": "continue_project",
                "entities": {},
            }

        # =========================================
        # OPEN WORKSPACE
        # =========================================

        if (
            "workspace" in match_text
            and any(
                word in match_text
                for word in ["open", "start", "continue"]
            )
        ):
            return {
                "intent": "start_workspace",
                "entities": {
                    "workspace": "Backend Development",
                },
            }



        # =========================================
        # FILE AND FOLDER NAVIGATION
        # =========================================

        # Find a file.
        find_match = re.fullmatch(
            r"find\s+(?:file\s+)?(.+)",
            normalized,
            re.IGNORECASE,
        )

        if find_match:
            filename = find_match.group(1).strip().strip("\"'")

            return {
                "intent": "find_file",
                "entities": {
                    "file": filename,
                },
            }

        # Open a folder: "open my Downloads folder".
        folder_match = re.fullmatch(
            r"open\s+(?:my\s+)?(.+?)\s+folder",
            normalized,
            re.IGNORECASE,
        )

        if folder_match:
            return {
                "intent": "open_folder",
                "entities": {
                    "folder": folder_match.group(1).strip(),
                },
            }

        # Open a folder: "open folder Downloads".
        folder_match = re.fullmatch(
            r"open\s+folder\s+(.+)",
            normalized,
            re.IGNORECASE,
        )

        if folder_match:
            return {
                "intent": "open_folder",
                "entities": {
                    "folder": folder_match.group(1).strip(),
                },
            }

        # Open a file inside a registered project.
        project_file_match = re.fullmatch(
            r"open\s+(?:file\s+)?(.+?)\s+in\s+(.+)",
            normalized,
            re.IGNORECASE,
        )

        if project_file_match:
            filename = project_file_match.group(1).strip().strip("\"'")
            project = project_file_match.group(2).strip()

            if re.search(r"\.[A-Za-z0-9][A-Za-z0-9._-]*$", filename):
                return {
                    "intent": "open_file",
                    "entities": {
                        "file": filename,
                        "project": project,
                    },
                }

        # Open a file by its filename.
        file_match = re.fullmatch(
            r"open\s+file\s+(.+)",
            normalized,
            re.IGNORECASE,
        )

        if file_match:
            return {
                "intent": "open_file",
                "entities": {
                    "file": file_match.group(1).strip().strip("\"'"),
                },
            }

        # Also recognise "open README.md".
        file_match = re.fullmatch(
            r"open\s+(.+\.[A-Za-z0-9][A-Za-z0-9._-]*)",
            normalized,
            re.IGNORECASE,
        )

        if file_match:
            return {
                "intent": "open_file",
                "entities": {
                    "file": file_match.group(1).strip().strip("\"'"),
                },
            }

        # =========================================
        # WEBSITE SHORTCUTS
        # =========================================

        website_shortcuts = {
            "youtube": "https://www.youtube.com",
            "google": "https://www.google.com",
            "github": "https://github.com",
            "facebook": "https://www.facebook.com",
            "instagram": "https://www.instagram.com",
            "linkedin": "https://www.linkedin.com",
            "reddit": "https://www.reddit.com",
            "stackoverflow": "https://stackoverflow.com",
            "stackoverflow.com": "https://stackoverflow.com",
            "gmail": "https://mail.google.com",
            "netlify": "https://www.netlify.com",
            "vercel": "https://vercel.com",
        }

        # =========================================
        # WEBSITE NAVIGATION
        # =========================================

        website_actions = (
            "navigate to ",
            "go to ",
            "visit ",
            "open ",
        )

        domain_pattern = (
            r"^(?:https?://)?"
            r"(?:www\.)?"
            r"[a-z0-9-]+"
            r"(?:\.[a-z0-9-]+)+"
            r"(?::\d+)?"
            r"(?:[/?#].*)?$"
        )

        for action in website_actions:

            if match_text.startswith(action):

                destination = normalized[len(action):].strip()

                if not destination:
                    break

                destination_lower = destination.lower()

                # Known website shortcuts.
                if destination_lower in website_shortcuts:
                    return {
                        "intent": "browser_open",
                        "entities": {
                            "url": website_shortcuts[destination_lower],
                        },
                    }

                # Full domain or URL.
                if re.fullmatch(domain_pattern, destination_lower):

                    url = destination

                    if not url.startswith(("http://", "https://")):
                        url = "https://" + url

                    return {
                        "intent": "browser_open",
                        "entities": {
                            "url": url,
                        },
                    }

                # Do not classify arbitrary words as websites.
                break

        
        # =========================================
        # CLOSE PROCESS
        # =========================================

        close_actions = (
            "close application ",
            "close process ",
            "close ",
            "quit application ",
            "quit ",
            "terminate application ",
            "terminate process ",
            "terminate ",
        )

        for action in close_actions:

            if match_text.startswith(action):

                application = normalized[len(action):].strip()

                if application:
                    return {
                        "intent": "close_process",
                        "entities": {
                            "application": application,
                        },
                    }

        # =========================================
        # OPEN APPLICATION
        # =========================================

        application_actions = (
            "open ",
            "launch ",
            "start ",
            "run ",
        )

        for action in application_actions:

            action_prefix = f"{action}"

            if match_text.startswith(action_prefix):

                app = normalized[len(action_prefix):].strip()

                if app:
                    return {
                        "intent": "open_application",
                        "entities": {
                            "application": app,
                        },
                    }

        # =========================================
        # =========================================
        # MEMORY COMMANDS
        # =========================================

        # Remember a preferred backend language.
        match = re.fullmatch(
            r"remember\s+that\s+i\s+prefer\s+(.+?)"
            r"\s+for\s+backend\s+development",
            normalized,
            flags=re.IGNORECASE,
        )

        if match:
            return {
                "intent": "remember",
                "entities": {
                    "key": "preferred backend language",
                    "value": match.group(1).strip(),
                },
            }

        # Remember a general fact: "Remember my name is Favour".
        match = re.fullmatch(
            r"remember\s+(?:that\s+)?my\s+(.+?)\s+is\s+(.+)",
            normalized,
            flags=re.IGNORECASE,
        )

        if match:
            return {
                "intent": "remember",
                "entities": {
                    "key": match.group(1).strip(),
                    "value": match.group(2).strip(),
                },
            }

        # Update an existing memory.
        match = re.fullmatch(
            r"update\s+my\s+(.+?)\s+to\s+(.+)",
            normalized,
            flags=re.IGNORECASE,
        )

        if match:
            return {
                "intent": "update_memory",
                "entities": {
                    "key": match.group(1).strip(),
                    "value": match.group(2).strip(),
                },
            }

        # Forget a saved memory.
        match = re.fullmatch(
            r"forget\s+my\s+(.+)",
            normalized,
            flags=re.IGNORECASE,
        )

        if match:
            return {
                "intent": "forget",
                "entities": {
                    "key": match.group(1).strip(),
                },
            }

        # Recall a preferred backend language.
        if re.fullmatch(
            r"what\s+backend\s+language\s+do\s+i\s+prefer",
            normalized,
            flags=re.IGNORECASE,
        ):
            return {
                "intent": "recall",
                "entities": {
                    "key": "preferred backend language",
                },
            }

        # Recall a general saved fact.
        match = re.fullmatch(
            r"what\s+is\s+my\s+(.+)",
            normalized,
            flags=re.IGNORECASE,
        )

        if match:
            return {
                "intent": "recall",
                "entities": {
                    "key": match.group(1).strip(),
                },
            }

                # WHATSAPP MESSAGE COMMANDS
        # =========================================

        def build_whatsapp_result(
            recipient,
            instruction,
            message_mode=None,
        ):
            missing_fields = []

            if not recipient:
                missing_fields.append("recipient")

            if not instruction:
                missing_fields.append("message_instruction")

            return {
                "intent": "send_whatsapp_message",
                "entities": {
                    "recipient": recipient.strip() if recipient else None,
                    "message_instruction": (
                        instruction.strip() if instruction else None
                    ),
                    "message_mode": message_mode,
                    "missing_fields": missing_fields,
                },
            }

        # Pattern 0:
        # "Send My New MTN Line a WhatsApp message saying hello"
        match = re.fullmatch(
            r"send\s+(.+?)\s+"
            r"(?:a\s+)?(?:whatsapp\s+)?message"
            r"\s+(?:saying|that)\s+(.+)",
            original,
            re.IGNORECASE,
        )

        if match:
            return build_whatsapp_result(
                match.group(1),
                match.group(2),
                "explicit",
            )
        
        # Pattern 1:
        # "ask my girlfriend if she has eaten"
        # "ask John whether he received the payment"
        match = re.fullmatch(
            r"ask\s+(.+?)\s+"
            r"((?:if|whether|what|when|where|why|how)\s+.+)",
            normalized,
            re.IGNORECASE,
        )

        if match:
            return build_whatsapp_result(
                match.group(1),
                match.group(2),
                "compose",
            )

        # Pattern 2:
        # "send a WhatsApp message to Sarah saying hello"
        match = re.fullmatch(
            r"send\s+(?:a\s+)?(?:whatsapp\s+)?message"
            r"(?:\s+to\s+(.+?))?"
            r"(?:\s+(?:saying|that)\s+(.+))?",
            normalized,
            re.IGNORECASE,
        )

        if match:
            recipient = match.group(1)
            instruction = match.group(2)

            return build_whatsapp_result(
                recipient,
                instruction,
                "explicit" if instruction else None,
            )

        # Pattern 3:
        # "send my girlfriend a sweet good morning message"
        match = re.fullmatch(
            r"send\s+(.+?)\s+((?:a|an|the)\s+.+\s+message)",
            normalized,
            re.IGNORECASE,
        )

        if match:
            return build_whatsapp_result(
                match.group(1),
                match.group(2),
                "compose",
            )

        # Pattern 4:
        # "message Mum that I'll call her later"
        # "message Sarah saying hello"
        match = re.fullmatch(
            r"message\s+(.+?)\s+(?:that|saying)\s+(.+)",
            normalized,
            re.IGNORECASE,
        )

        if match:
            return build_whatsapp_result(
                match.group(1),
                match.group(2),
                "explicit",
            )

        # Pattern 5:
        # "tell John I'm on my way"
        match = re.fullmatch(
            r"tell\s+(.+?)\s+"
            r"(i['’]m|i am|i'll|i will|i've|i have|"
            r"we['’]re|we are|we'll|we will|"
            r"can you|please)\s+(.+)",
            normalized,
            re.IGNORECASE,
        )

        if match:
            recipient = match.group(1)
            instruction = " ".join(
                part for part in match.groups()[1:] if part
            )

            return build_whatsapp_result(
                recipient,
                instruction,
                "explicit",
            )

        # Pattern 6:
        # "send Mum a message"
        match = re.fullmatch(
            r"send\s+(.+?)\s+(?:a|an|the)\s+message",
            normalized,
            re.IGNORECASE,
        )

        if match:
            return build_whatsapp_result(
                match.group(1),
                None,
            )

        # Pattern 7:
        # "send a WhatsApp message"
        match = re.fullmatch(
            r"send\s+(?:a\s+)?(?:whatsapp\s+)?message",
            normalized,
            re.IGNORECASE,
        )

        if match:
            return build_whatsapp_result(
                None,
                None,
            )


        # =========================================
        # UNKNOWN
        # =========================================

        return {
            "intent": "unknown",
            "entities": {},
        }
