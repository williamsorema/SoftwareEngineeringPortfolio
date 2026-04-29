#!/usr/bin/env python3
"""
Session Log Aggregator

Real-time system that combines all individual JSON log entries into a single 
consolidated JSON file per session as the chatbot is being used, providing 
a complete session timeline in one file.

Complete Timeline Captured:
Document Search → RAG Decision → Document Search → RAG Decision → Document 
Search → RAG Decision → Context Building → Document Search → RAG Decision →
Document Search → RAG Decision → Context Building → Response Generation → etc.

Usage:
    python session_log_aggregator.py --daemon
    python session_log_aggregator.py --watch-session=<session_id>
    python session_log_aggregator.py --latest-session
"""

import json
import os
import time
import threading
from datetime import datetime
from typing import Dict, List, Optional, Any, Set
import argparse
from dataclasses import dataclass, asdict
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import fcntl
from pathlib import Path


@dataclass
class SessionLogEntry:
    """Represents a single log entry in a session timeline."""
    timestamp: str
    step: str
    source: str
    data: Dict[str, Any]
    step_number: int
    operation_id: Optional[str] = None
    duration_ms: Optional[float] = None


@dataclass
class SessionLog:
    """Represents a complete session log with all entries."""
    session_id: str
    user_id: str
    question: str
    session_start: str
    session_end: Optional[str]
    status: str  # active, completed, error
    timeline: List[SessionLogEntry]
    performance_summary: Dict[str, Any]
    last_updated: str


class LogFileHandler(FileSystemEventHandler):
    """Handles file system events for log files."""
    
    def __init__(self, aggregator):
        self.aggregator = aggregator
        self.last_positions = {}
        
    def on_modified(self, event):
        if event.is_directory:
            return
            
        filepath = event.src_path
        if filepath.endswith('.log'):
            self.aggregator.process_log_file_updates(filepath)


class SessionLogAggregator:
    """Real-time log aggregator that combines all log entries into session files."""
    
    def __init__(self, logs_dir: str = "logs", output_dir: str = "logs/sessions"):
        self.logs_dir = Path(logs_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Active sessions in memory
        self.active_sessions: Dict[str, SessionLog] = {}
        
        # File watching
        self.observer = Observer()
        self.handler = LogFileHandler(self)
        
        # Track file positions to read only new content
        self.file_positions = {}
        
        # Step mapping from log types to step names
        self.step_mapping = {
            'rag_search': 'document_search',
            'rag_analysis': 'document_analysis',
            'rag_decision': 'rag_decision',
            'rag_context': 'context_building',
            'chatbot_request': 'request_received',
            'chatbot_response': 'response_generation',
            'ai_service_orchestration': 'pipeline_orchestration',
            'user_interaction': 'user_interaction'
        }
        
        # Files to monitor
        self.monitored_files = [
            'chatbot.log',
            'user_interactions.log',
            'response_generation.log',
            'ai_service_errors.log'
        ]
        
        # Load existing sessions
        self.load_existing_sessions()
        
    def load_existing_sessions(self):
        """Load existing session files to continue aggregation."""
        try:
            session_files = list(self.output_dir.glob('*.json'))
            for session_file in session_files:
                if session_file.name == 'session_index.json':
                    continue
                    
                try:
                    with open(session_file, 'r') as f:
                        session_data = json.load(f)
                        
                    # Only load active sessions
                    if session_data.get('status') == 'active':
                        session_log = SessionLog(
                            session_id=session_data['session_id'],
                            user_id=session_data['user_id'],
                            question=session_data['question'],
                            session_start=session_data['session_start'],
                            session_end=session_data.get('session_end'),
                            status=session_data['status'],
                            timeline=[SessionLogEntry(**entry) for entry in session_data['timeline']],
                            performance_summary=session_data['performance_summary'],
                            last_updated=session_data['last_updated']
                        )
                        self.active_sessions[session_data['session_id']] = session_log
                        
                except Exception as e:
                    print(f"Warning: Could not load session file {session_file}: {e}")
                    
        except Exception as e:
            print(f"Warning: Could not load existing sessions: {e}")
            
    def start_monitoring(self):
        """Start monitoring log files for changes."""
        print(f"Starting log monitoring in {self.logs_dir}")
        
        # Initialize file positions to 0 to process all existing content
        for filename in self.monitored_files:
            filepath = self.logs_dir / filename
            if filepath.exists():
                self.file_positions[str(filepath)] = 0
                
        # Start file watcher
        self.observer.schedule(self.handler, str(self.logs_dir), recursive=False)
        self.observer.start()
        
        # Initial processing of existing log content
        self.process_existing_logs()
        
        print(f"Monitoring started. Active sessions: {len(self.active_sessions)}")
        
    def process_existing_logs(self):
        """Process existing log content that hasn't been aggregated yet."""
        for filename in self.monitored_files:
            filepath = self.logs_dir / filename
            if filepath.exists():
                self.process_log_file_updates(str(filepath))
                
    def process_log_file_updates(self, filepath: str):
        """Process new content added to a log file."""
        try:
            if not os.path.exists(filepath):
                return
                
            current_size = os.path.getsize(filepath)
            last_position = self.file_positions.get(filepath, 0)
            
            if current_size <= last_position:
                return  # No new content
                
            # Read new content
            with open(filepath, 'r') as f:
                f.seek(last_position)
                new_content = f.read()
                
            # Update position
            self.file_positions[filepath] = current_size
            
            # Process new lines
            if new_content.strip():
                lines = new_content.strip().split('\n')
                for line in lines:
                    if line.strip():
                        self.process_log_entry(filepath, line.strip())
                        
        except Exception as e:
            print(f"Error processing log file {filepath}: {e}")
            
    def process_log_entry(self, filepath: str, entry_line: str):
        """Process a single log entry and add it to the appropriate session."""
        try:
            entry = json.loads(entry_line)
            session_id = entry.get('session_id')
            
            if not session_id:
                return  # Skip entries without session_id
                
            # Determine step type and source
            step_type = self.determine_step_type(entry)
            source = os.path.basename(filepath).replace('.log', '')
            
            # Create session if it doesn't exist
            if session_id not in self.active_sessions:
                self.create_new_session(session_id, entry)
                
            # Add entry to session
            self.add_entry_to_session(session_id, entry, step_type, source)
            
        except json.JSONDecodeError:
            # Skip non-JSON lines
            pass
        except Exception as e:
            print(f"Error processing log entry: {e}")
            
    def determine_step_type(self, entry: Dict[str, Any]) -> str:
        """Determine the step type from a log entry."""
        # Check for explicit type field
        if 'type' in entry:
            return self.step_mapping.get(entry['type'], entry['type'])
            
        # Check for operation type
        if 'operation_type' in entry:
            return self.step_mapping.get(entry['operation_type'], entry['operation_type'])
            
        # Check for interaction type
        if 'interaction_type' in entry:
            return self.step_mapping.get(entry['interaction_type'], entry['interaction_type'])
            
        # Fallback to message-based detection
        message = entry.get('message', '').lower()
        if 'request' in message:
            return 'request_received'
        elif 'response' in message:
            return 'response_generation'
        elif 'search' in message:
            return 'document_search'
        elif 'decision' in message:
            return 'rag_decision'
        else:
            return 'unknown'
            
    def create_new_session(self, session_id: str, entry: Dict[str, Any]):
        """Create a new session from the first log entry."""
        user_id = entry.get('user_id', 'unknown')
        question = self.extract_question(entry)
        timestamp = entry.get('timestamp', datetime.now().isoformat())
        
        session_log = SessionLog(
            session_id=session_id,
            user_id=user_id,
            question=question,
            session_start=timestamp,
            session_end=None,
            status='active',
            timeline=[],
            performance_summary={
                'total_time_ms': 0,
                'steps_completed': 0,
                'rag_used': False,
                'response_generated': False
            },
            last_updated=timestamp
        )
        
        self.active_sessions[session_id] = session_log
        print(f"Created new session: {session_id}")
        
    def extract_question(self, entry: Dict[str, Any]) -> str:
        """Extract the question from a log entry."""
        # Try different possible locations for the question
        if 'data' in entry and 'question' in entry['data']:
            return entry['data']['question']
        elif 'metrics' in entry and 'question' in entry['metrics']:
            return entry['metrics']['question']
        elif 'question' in entry:
            return entry['question']
        else:
            # Try to infer from session_id for debugging
            session_id = entry.get('session_id', 'unknown')
            return f'Question for session {session_id[:8]}...'
            
    def add_entry_to_session(self, session_id: str, entry: Dict[str, Any], step_type: str, source: str):
        """Add a log entry to a session's timeline."""
        session = self.active_sessions[session_id]
        
        # Create timeline entry
        timeline_entry = SessionLogEntry(
            timestamp=entry.get('timestamp', datetime.now().isoformat()),
            step=step_type,
            source=source,
            data=entry,
            step_number=len(session.timeline) + 1,
            operation_id=entry.get('operation_id'),
            duration_ms=entry.get('metrics', {}).get('generation_latency_ms')
        )
        
        # Check for duplicates before adding
        entry_key = (timeline_entry.timestamp, timeline_entry.step, timeline_entry.operation_id)
        existing_keys = [(e.timestamp, e.step, e.operation_id) for e in session.timeline]
        
        if entry_key in existing_keys:
            print(f"Skipping duplicate entry for session {session_id}: {step_type} at {timeline_entry.timestamp}")
            return
        
        session.timeline.append(timeline_entry)
        session.last_updated = timeline_entry.timestamp
        
        # Update performance summary
        self.update_performance_summary(session, entry, step_type)
        
        # Check if session is complete
        if step_type == 'response_generation':
            session.status = 'completed'
            session.session_end = timeline_entry.timestamp
            
        # Save session file
        self.save_session_file(session)
        
    def update_performance_summary(self, session: SessionLog, entry: Dict[str, Any], step_type: str):
        """Update the performance summary for a session."""
        session.performance_summary['steps_completed'] = len(session.timeline)
        
        # Check for RAG usage
        if step_type == 'rag_decision':
            data = entry.get('data', {})
            if data.get('using_rag'):
                session.performance_summary['rag_used'] = True
                
        # Check for response generation
        if step_type == 'response_generation':
            session.performance_summary['response_generated'] = True
            
        # Calculate total time
        if len(session.timeline) > 1:
            start_time = datetime.fromisoformat(session.session_start.replace('Z', '+00:00'))
            end_time = datetime.fromisoformat(session.last_updated.replace('Z', '+00:00'))
            session.performance_summary['total_time_ms'] = (end_time - start_time).total_seconds() * 1000
            
    def save_session_file(self, session: SessionLog):
        """Save a session to its JSON file with atomic write."""
        filepath = self.output_dir / f"{session.session_id}.json"
        temp_filepath = filepath.with_suffix('.tmp')
        
        try:
            # Write to temporary file first
            with open(temp_filepath, 'w') as f:
                json.dump(asdict(session), f, indent=2, default=str)
                
            # Atomic rename
            temp_filepath.rename(filepath)
            
        except Exception as e:
            print(f"Error saving session file {filepath}: {e}")
            if temp_filepath.exists():
                temp_filepath.unlink()
                
    def get_session_log(self, session_id: str) -> Optional[SessionLog]:
        """Get a session log by ID."""
        if session_id in self.active_sessions:
            return self.active_sessions[session_id]
            
        # Try to load from file
        filepath = self.output_dir / f"{session_id}.json"
        if filepath.exists():
            try:
                with open(filepath, 'r') as f:
                    session_data = json.load(f)
                    
                return SessionLog(
                    session_id=session_data['session_id'],
                    user_id=session_data['user_id'],
                    question=session_data['question'],
                    session_start=session_data['session_start'],
                    session_end=session_data.get('session_end'),
                    status=session_data['status'],
                    timeline=[SessionLogEntry(**entry) for entry in session_data['timeline']],
                    performance_summary=session_data['performance_summary'],
                    last_updated=session_data['last_updated']
                )
            except Exception as e:
                print(f"Error loading session {session_id}: {e}")
                
        return None
        
    def get_latest_session(self) -> Optional[SessionLog]:
        """Get the most recent session."""
        if not self.active_sessions:
            return None
            
        # Find the most recent session
        latest_session = max(
            self.active_sessions.values(),
            key=lambda s: s.last_updated
        )
        return latest_session
        
    def list_active_sessions(self) -> List[str]:
        """List all active session IDs."""
        return list(self.active_sessions.keys())
        
    def cleanup_completed_sessions(self, max_active: int = 100):
        """Clean up completed sessions from memory."""
        completed_sessions = [
            session_id for session_id, session in self.active_sessions.items()
            if session.status == 'completed'
        ]
        
        if len(self.active_sessions) > max_active:
            # Remove oldest completed sessions
            for session_id in completed_sessions[:len(completed_sessions) - max_active]:
                del self.active_sessions[session_id]
                print(f"Cleaned up session: {session_id}")
                
    def stop_monitoring(self):
        """Stop monitoring log files."""
        self.observer.stop()
        self.observer.join()
        print("Monitoring stopped")
        
    def run_daemon(self):
        """Run as a daemon process."""
        self.start_monitoring()
        
        try:
            while True:
                time.sleep(30)  # Check every 30 seconds
                self.cleanup_completed_sessions()
                
        except KeyboardInterrupt:
            print("Shutting down...")
            self.stop_monitoring()


def main():
    """Main CLI interface."""
    parser = argparse.ArgumentParser(description="Session Log Aggregator")
    parser.add_argument("--daemon", action="store_true", help="Run as daemon")
    parser.add_argument("--watch-session", help="Watch specific session in real-time")
    parser.add_argument("--latest-session", action="store_true", help="Get latest session")
    parser.add_argument("--list-active", action="store_true", help="List active sessions")
    parser.add_argument("--logs-dir", default="logs", help="Directory containing log files")
    parser.add_argument("--output-dir", default="logs/sessions", help="Directory for session files")
    
    args = parser.parse_args()
    
    aggregator = SessionLogAggregator(args.logs_dir, args.output_dir)
    
    if args.daemon:
        print("Starting Session Log Aggregator daemon...")
        aggregator.run_daemon()
        
    elif args.watch_session:
        print(f"Watching session: {args.watch_session}")
        aggregator.start_monitoring()
        
        try:
            while True:
                session = aggregator.get_session_log(args.watch_session)
                if session:
                    print(f"Session {args.watch_session}: {len(session.timeline)} steps, "
                          f"status: {session.status}, last updated: {session.last_updated}")
                else:
                    print(f"Session {args.watch_session} not found")
                time.sleep(2)
                
        except KeyboardInterrupt:
            aggregator.stop_monitoring()
            
    elif args.latest_session:
        aggregator.start_monitoring()
        time.sleep(2)  # Give it time to process
        
        session = aggregator.get_latest_session()
        if session:
            print(f"Latest session: {session.session_id}")
            print(f"Question: {session.question}")
            print(f"Status: {session.status}")
            print(f"Steps: {len(session.timeline)}")
            print(f"File: {args.output_dir}/{session.session_id}.json")
            
            # Also show the file contents
            print("\nSession file contents:")
            filepath = Path(args.output_dir) / f"{session.session_id}.json"
            if filepath.exists():
                with open(filepath, 'r') as f:
                    print(f.read())
        else:
            print("No active sessions found")
            
        aggregator.stop_monitoring()
            
    elif args.list_active:
        aggregator.start_monitoring()
        time.sleep(1)  # Give it time to process
        
        active_sessions = aggregator.list_active_sessions()
        print(f"Active sessions ({len(active_sessions)}):")
        for session_id in active_sessions:
            session = aggregator.get_session_log(session_id)
            if session:
                print(f"  {session_id}: {session.question[:50]}... ({session.status})")
                
    else:
        print("Please specify an action: --daemon, --watch-session, --latest-session, or --list-active")


if __name__ == "__main__":
    main()