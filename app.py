import streamlit as st
import json
import pandas as pd
import time
from typing import Dict, Any, List
import base64
from datetime import datetime
from io import BytesIO
import PyPDF2
import os
from dotenv import load_dotenv

load_dotenv()
# Azure AI Projects imports
try:
    from azure.ai.projects import AIProjectClient
    from azure.identity import ClientSecretCredential
    from azure.ai.agents.models import ListSortOrder
    from azure.ai.agents import AgentsClient
    AZURE_AI_AVAILABLE = True
except ImportError:
    AZURE_AI_AVAILABLE = False
    st.error("❌ Azure AI Projects SDK not installed. Please install: pip install azure-ai-projects azure-identity")

# Configure Streamlit page
st.set_page_config(
    page_title="Azure AI Agents Document Insights",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1e3a8a;
        text-align: center;
        margin-bottom: 2rem;
    }
    .agent-card {
        background-color: #f8fafc;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #3b82f6;
        margin: 1rem 0;
    }
    .status-success {
        color: #16a34a;
        font-weight: bold;
    }
    .status-error {
        color: #dc2626;
        font-weight: bold;
    }
    .status-processing {
        color: #f59e0b;
        font-weight: bold;
    }
    .message-user {
        background-color: #dbeafe;
        padding: 0.5rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .message-agent {
        background-color: #f0f9ff;
        padding: 0.5rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .thread-info {
        background-color: #f1f5f9;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
            
    .result-tile {
        border: 1px solid #ddd;
        border-radius: 6px;
        padding: 8px 12px;
        margin: 6px 0;
        background-color: #f9f9f9;
    }
    .message-user {
        background-color: #e6f7ff;
        padding: 8px 12px;
        border-radius: 6px;
        margin: 6px 0;
    }
    .message-agent {
        background-color: #f6f6f6;
        padding: 8px 12px;
        border-radius: 6px;
        margin: 6px 0;
    }
</style>
""", unsafe_allow_html=True)

class AzureAIAgentUI:
    def __init__(self):
        self.tenant_id = os.getenv("TENANT-ID")
        self.client_id = os.getenv("CLIENT-ID")
        self.client_secret = os.getenv("CLIENT-SECRET")
        self.agent_project_endpoint = os.getenv("AGENT-PROJECT-ENDPOINT")

        self.initialize_session_state()
    
    def initialize_session_state(self):
        """Initialize session state variables"""
        if 'processing_history' not in st.session_state:
            st.session_state.processing_history = []
        if 'project_client' not in st.session_state:
            st.session_state.project_client = None
        if 'available_agents' not in st.session_state:
            st.session_state.available_agents = []
        if 'current_thread' not in st.session_state:
            st.session_state.current_thread = None

    def render_auth_config(self):
        """Render Azure authentication configuration"""
        st.sidebar.header("🔐 Azure AI Projects Configuration")
        
        with st.sidebar.expander("Authentication", expanded=True):
            tenant_id = st.text_input(
                "Tenant ID",
                value=self.tenant_id,
                help="Azure AD Tenant ID",
                type="password"
            )
            
            client_id = st.text_input(
                "Client ID",
                value=self.client_id,
                help="Azure AD Application Client ID",
                type="password"
            )
            
            client_secret = st.text_input(
                "Client Secret",
                value=self.client_secret,
                help="Azure AD Application Client Secret",
                type="password"
            )
        
        with st.sidebar.expander("Project Configuration", expanded=True):
            project_endpoint = st.text_input(
                "Project Endpoint",
                value=self.agent_project_endpoint,
                help="Azure AI Project endpoint URL"
            )
        
        return {
            "tenant_id": tenant_id,
            "client_id": client_id,
            "client_secret": client_secret,
            "project_endpoint": project_endpoint
        }

    def connect_to_project(self, config: Dict):
        """Connect to Azure AI Project and get available agents"""
        if not AZURE_AI_AVAILABLE:
            return False
        
        try:
            # Set up credential
            credential = ClientSecretCredential(
                tenant_id=config["tenant_id"],
                client_id=config["client_id"],
                client_secret=config["client_secret"]
            )
            
            # Create project client
            project = AIProjectClient(
                credential=credential,
                endpoint=config["project_endpoint"]
            )
            
            st.session_state.project_client = project
            
            # Get available agents
            agents = project.agents.list_agents()
            st.session_state.available_agents = [(agent.id, agent.name) for agent in agents]
            
            return True
            
        except Exception as e:
            st.error(f"❌ Failed to connect to Azure AI Project: {str(e)}")
            return False

    def render_agent_selection(self):
        """Render agent selection"""
        st.sidebar.header("🤖 Agent Selection")
        
        if st.session_state.available_agents:
            agent_options = [f"{name} ({id})" for id, name in st.session_state.available_agents]
            selected_agent = st.sidebar.selectbox(
                "Select Agent",
                options=agent_options,
                help="Choose the agent to use for document analysis"
            )
            
            if selected_agent:
                # Extract agent ID from selection
                agent_id = selected_agent.split('(')[-1].strip(')')
                return agent_id
        else:
            st.sidebar.warning("⚠️ No agents available. Please connect to the project first.")
            return None

    def encode_file_for_agent(self, file):
        """Encode file for sending to agent"""
        file_content = file.read()
        file.seek(0)  # Reset file pointer
        
        # Convert to base64 for text transmission
        # encoded_content = base64.b64encode(file_content).decode('utf-8')

        pdf_reader = PyPDF2.PdfReader(BytesIO(file_content))

        content = " ".join([page.extract_text() for page in pdf_reader.pages])

        # print(content)
        return {
            "filename": file.name,
            "content_type": file.type,
            "size": len(file_content),
            "content": content
        }

    def create_document_analysis_prompt(self, files: List):
        """Create a prompt for document analysis"""
        
        file_info = []
        for file in files:
            file_data = self.encode_file_for_agent(file)
            file_info.append(f"- {file_data['filename']} ({file_data['content_type']}, {file_data['size']} bytes)\n{file_data['content']}")
        
        files_text = "\n".join(file_info)

        # print(files_text)
        prompt = f"""Please analyze the following document(s):

        **Document to analyze:**
        {files_text}

        Please provide your analysis based on your configured instructions."""

        return prompt

    def call_azure_agent(self, agent_id: str, files: List):
        """Call Azure AI Agent for document analysis"""
        
        if not st.session_state.project_client:
            st.error("❌ Not connected to Azure AI Project")
            return None
        
        try:
            project = st.session_state.project_client
            
            # Get the agent
            with st.spinner("🔍 Getting agent information..."):
                agent = project.agents.get_agent(agent_id)
                st.success(f"✅ Connected to agent: {agent.name}")
            
            # Create or use existing thread
            if not st.session_state.current_thread:
                with st.spinner("🧵 Creating conversation thread..."):
                    thread = project.agents.threads.create()
                    st.session_state.current_thread = thread
                    st.info(f"📝 Created new thread: {thread.id}")
            else:
                thread = st.session_state.current_thread
                st.info(f"📝 Using existing thread: {thread.id}")
            
            # Create analysis prompt
            prompt = self.create_document_analysis_prompt(files)
            # with open("output.txt", 'w') as file:
            #     file.write(prompt)
            # Create message
            with st.spinner("💬 Sending message to agent..."):
                message = project.agents.messages.create(
                    thread_id=thread.id,
                    role="user",
                    content=prompt
                )
            
            # Create and process run
            with st.spinner("🤖 Agent is processing your request..."):
                run = project.agents.runs.create_and_process(
                    thread_id=thread.id,
                    agent_id=agent.id
                )
            
            # Check run status
            if run.status == "failed":
                st.error(f"❌ Run failed: {run.last_error}")
                return None
            
            # Get messages
            messages = project.agents.messages.list(
                thread_id=thread.id, 
                order=ListSortOrder.ASCENDING
            )
            
            # Process messages
            conversation = []
            for msg in list(messages)[-1:]:
                if msg.text_messages:
                    conversation.append({
                        "role": msg.role,
                        "content": msg.text_messages[-1].text.value,
                        "timestamp": datetime.now().isoformat()
                    })
            
            return {
                "job_id": f"job_{int(time.time())}",
                "agent_id": agent_id,
                "agent_name": agent.name,
                "thread_id": thread.id,
                "run_id": run.id,
                "run_status": run.status,
                "total_files": len(files),
                "files_processed": [f.name for f in files],
                "conversation": conversation,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            st.error(f"❌ Error calling agent: {str(e)}")
            return None

    def render_file_upload(self):
        """Render file upload section"""
        st.header("📁 Document Upload")
        
        uploaded_files = st.file_uploader(
            "Choose documents to analyze",
            type=['pdf', 'png', 'jpg', 'jpeg', 'tiff', 'bmp', 'docx', 'xlsx', 'txt', 'csv'],
            accept_multiple_files=True,
            help="Supported formats: PDF, Images, DOCX, XLSX, TXT, CSV"
        )
        
        if uploaded_files:
            st.success(f"✅ {len(uploaded_files)} file(s) ready for analysis")
            
            # Display file details
            file_details = []
            total_size = 0
            for file in uploaded_files:
                size_kb = file.size / 1024
                total_size += size_kb
                file_details.append({
                    "Filename": file.name,
                    "Type": file.type,
                    "Size (KB)": f"{size_kb:.2f}"
                })
                break
            
            df = pd.DataFrame(file_details)
            st.dataframe(df, use_container_width=True)
            st.info(f"📊 Total size: {total_size:.2f} KB")
        
        return uploaded_files
    
    
    def render_field(self, key, value, level=0):
        """Render a single field (recursively) as a tile"""
        indent = "&nbsp;" * (level * 4)

        # Case 1: Standard field with value + confidence
        if isinstance(value, dict) and "value" in value and "confidence" in value:
            display_val = value["value"] if value["value"] is not None else "No Data Found"
            confidence = f"{value['confidence']:.2f}" if value["confidence"] else "0.0"

            st.markdown(f"""
            <div class="result-tile" style="margin-left:{level*20}px">
                <strong>{indent}{key}:</strong> {display_val} <br>
                <em>Confidence:</em> {float(confidence)*100}%
            </div>
            """, unsafe_allow_html=True)

        # Case 2: Nested dict → recurse
        elif isinstance(value, dict):
            st.markdown(f"""
            <div class="result-group" style="margin-left:{level*20}px; font-weight:bold; margin-top:8px;">
                📂 {key}
            </div>
            """, unsafe_allow_html=True)
            for sub_k, sub_v in value.items():
                self.render_field(sub_k, sub_v, level + 1)

        # Case 3: List → iterate
        elif isinstance(value, list):
            st.markdown(f"""
            <div class="result-group" style="margin-left:{level*20}px; font-weight:bold; margin-top:8px;">
                📑 {key}
            </div>
            """, unsafe_allow_html=True)
            for idx, item in enumerate(value, start=1):
                self.render_field(f"{key}[{idx}]", item, level + 1)

        # Case 4: Primitive → display raw
        else:
            st.markdown(f"""
            <div class="result-tile" style="margin-left:{level*20}px">
                <strong>{indent}{key}:</strong> {value}
            </div>
            """, unsafe_allow_html=True)

    # def render_conversation(self, conversation: List[Dict]):
    #     """Render the conversation with the agent"""
    #     st.subheader("💬 Agent Conversation")
        
    #     for message in conversation[-2:]:
    #         if message["role"] == "user":
    #             st.markdown(f"""
    #             <div class="message-user">
    #                 <strong>👤 You:</strong><br>
    #                 {message["content"][:500]}{"..." if len(message["content"]) > 500 else ""}
    #             </div>
    #             """, unsafe_allow_html=True)
    #         else:
    #             st.markdown(f"""
    #             <div class="message-agent">
    #                 <strong>🤖 Agent:</strong><br>
    #                 {message["content"]}
    #             </div>
    #             """, unsafe_allow_html=True)

    def render_conversation(self, conversation: List[Dict]):
        """Render the conversation with the agent in tiles"""
        st.subheader("💬 Agent Conversation")

        for message in conversation:
            role = message["role"]
            content = message["content"]

            # User messages
            if role == "user":
                st.markdown(f"""
                <div class="message-user">
                    <strong>👤 You:</strong><br>
                    {content[:500]}{"..." if len(content) > 500 else ""}
                </div>
                """, unsafe_allow_html=True)
                continue

            # Agent messages → try JSON parse
            try:
                parsed = json.loads(content)
                st.markdown("""
                <div class="message-agent">
                    <strong>🤖 Agent:</strong>
                </div>
                """, unsafe_allow_html=True)

                if isinstance(parsed, dict):
                    for k, v in parsed.items():
                        self.render_field(k, v, level=0)
                else:
                    self.render_field("response", parsed)

            except Exception:
                # Fallback if not JSON
                st.markdown(f"""
                <div class="message-agent">
                    <strong>🤖 Agent:</strong><br>
                    {content}
                </div>
                """, unsafe_allow_html=True)


    def render_results(self, results: Dict):
        """Render analysis results"""
        if not results:
            return
        
        st.header("📊 Document Analysis Results")
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Job ID", results.get("job_id", "N/A"))
        with col2:
            st.metric("Agent", results.get("agent_name", "N/A"))
        with col3:
            st.metric("Files Processed", results.get("total_files", 0))
        with col4:
            st.metric("Status", results.get("run_status", "N/A"))
        
        # Thread information
        st.markdown(f"""
        <div class="thread-info">
            <strong>🧵 Thread ID:</strong> {results.get("thread_id", "N/A")}<br>
            <strong>🏃 Run ID:</strong> {results.get("run_id", "N/A")}<br>
            <strong>📁 Files:</strong> {", ".join(results.get("files_processed", []))}
        </div>
        """, unsafe_allow_html=True)
        
        # Render conversation
        if results.get("conversation"):
            self.render_conversation(results["conversation"])
        
        # Download options
        st.subheader("💾 Download Results")
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("📥 Download Full Results (JSON)"):
                json_str = json.dumps(results, indent=2)
                st.download_button(
                    label="Download JSON",
                    data=json_str,
                    file_name=f"agent_analysis_{results.get('job_id', 'unknown')}.json",
                    mime="application/json"
                )
        
        with col2:
            if st.button("📄 Download Conversation (TXT)"):
                conversation_text = ""
                for msg in results.get("conversation", []):
                    conversation_text += f"{msg['role'].upper()}: {msg['content']}\n\n"
                
                st.download_button(
                    label="Download Conversation",
                    data=conversation_text,
                    file_name=f"conversation_{results.get('job_id', 'unknown')}.txt",
                    mime="text/plain"
                )

    def render_thread_management(self):
        """Render thread management options"""
        st.sidebar.header("🧵 Thread Management")
        
        if st.session_state.current_thread:
            st.sidebar.success(f"Active Thread: {st.session_state.current_thread.id[:8]}...")
            
            if st.sidebar.button("🔄 New Thread"):
                st.session_state.current_thread = None
                st.rerun()
        else:
            st.sidebar.info("No active thread - will create new one")

    def render_history(self):
        """Render processing history"""
        if st.session_state.processing_history:
            st.header("📚 Processing History")
            
            for job in reversed(st.session_state.processing_history[-5:]):  # Show last 5 jobs
                with st.expander(f"Job {job['job_id']} - {job['timestamp'][:19]}", expanded=False):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Agent:** {job.get('agent_name', 'N/A')}")
                        st.write(f"**Files:** {job.get('total_files', 0)}")
                        st.write(f"**Status:** {job.get('run_status', 'N/A')}")
                    with col2:
                        st.write(f"**Thread:** {job.get('thread_id', 'N/A')[:8]}...")
                        st.write(f"**Run:** {job.get('run_id', 'N/A')[:8]}...")

    def run(self):
        """Main application runner"""
        st.markdown('<h1 class="main-header">🤖 Azure AI Agents Document Insights</h1>', unsafe_allow_html=True)
        
        st.markdown("""
        This application connects to your Azure AI Project agents to analyze documents and extract insights.
        Configure your Azure credentials and select an agent to get started.
        """)
        
        if not AZURE_AI_AVAILABLE:
            st.error("❌ Azure AI Projects SDK not available. Please install the required packages.")
            return
        
        # Render configuration
        auth_config = self.render_auth_config()
        
        # Connect to project
        if st.sidebar.button("🔌 Connect to Project"):
            if all([auth_config["tenant_id"], auth_config["client_id"], 
                   auth_config["client_secret"], auth_config["project_endpoint"]]):
                if self.connect_to_project(auth_config):
                    st.sidebar.success("✅ Connected to Azure AI Project!")
                    st.rerun()
            else:
                st.sidebar.error("❌ Please provide all configuration details")
        
        # Show connection status
        if st.session_state.project_client:
            st.sidebar.success("🟢 Connected to Project")
            st.sidebar.write(f"**Available Agents:** {len(st.session_state.available_agents)}")
        else:
            st.sidebar.warning("🔴 Not connected to project")
        
        # Agent selection and thread management
        selected_agent_id = self.render_agent_selection()
        self.render_thread_management()
        
        # Main content area
        uploaded_files = self.render_file_upload()
        
        # Process button
        if uploaded_files and selected_agent_id and st.button("🚀 Analyze Documents", type="primary", use_container_width=True):
            # Call Azure AI Agent
            results = self.call_azure_agent(selected_agent_id, uploaded_files)
            
            if results:
                # Store in history
                st.session_state.processing_history.append(results)
                
                # Render results
                self.render_results(results)
        elif uploaded_files and not selected_agent_id:
            st.warning("⚠️ Please connect to the project and select an agent first")
        elif not uploaded_files:
            st.info("📁 Please upload documents to analyze")
        
        # Render history
        self.render_history()
        
        # Footer
        st.markdown("---")
        st.markdown("*Azure AI Agents Document Insights - Built with Sumant*")

# Run the application
if __name__ == "__main__":
    app = AzureAIAgentUI()
    app.run()