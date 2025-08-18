# Content Moderation API

A robust FastAPI-based content moderation service that analyzes user-submitted content (text and images) for inappropriate material using OpenAI's AI models. The service provides real-time content classification, stores results in a database, and offers analytics dashboards for monitoring content moderation trends.

## 🚀 Features

- **Text & Image Moderation**: Analyze both text content and images (via URL or file upload)
- **AI-Powered Classification**: Uses OpenAI GPT models for intelligent content classification
- **Asynchronous Processing**: Background task processing with Redis for scalable operations
- **Real-time Status Tracking**: Monitor moderation request status in real-time
- **Database Storage**: Persistent storage of moderation requests and results
- **Analytics Dashboard**: Track moderation statistics and trends
- **Dockerized Deployment**: Complete containerized setup with Docker Compose
- **RESTful API**: Well-documented REST API endpoints

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI App   │────│   Redis Cache   │────│  OpenAI API     │
│                 │    │                 │    │                 │
│ • REST Endpoints│    │ • Task Queue    │    │ • Text Analysis │
│ • Background    │    │ • Status Cache  │    │ • Image Analysis│
│   Tasks         │    │ • Session Store │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │
         │                       │
         ▼                       ▼
┌─────────────────┐    ┌─────────────────┐
│  SQLite DB      │    │   Celery        │
│                 │    │   Workers       │
│ • Requests      │    │                 │
│ • Results       │    │ • Async Tasks   │
│ • Notifications │    │ • Job Monitoring│
└─────────────────┘    └─────────────────┘
```

## 📋 Content Classification

The system classifies content into four categories:

- **🔴 Toxic**: Hate speech, threats, or harmful content
- **🟡 Spam**: Promotional, repetitive, or irrelevant content  
- **🟠 Harassment**: Bullying, personal attacks, or targeted harassment
- **🟢 Safe**: Appropriate and acceptable content

## 🛠️ Technology Stack

- **Backend**: FastAPI (Python 3.13)
- **Database**: SQLite with SQLAlchemy ORM
- **Cache & Queue**: Redis
- **Task Processing**: Celery with Flower monitoring
- **AI/ML**: OpenAI GPT models (gpt-4o-mini, gpt-5-nano)
- **Containerization**: Docker & Docker Compose
- **Async Support**: asyncio, aiosqlite

## 📦 Installation & Setup

### Prerequisites

- Python 3.13+
- Docker & Docker Compose
- OpenAI API Key

### 1. Clone the Repository

```bash
git clone https://github.com/harry-urek/content-mod.git
cd content-mod
```

### 2. Environment Configuration

Create a `.env` file in the root directory:

```env
# Application settings
APP_NAME="Content Moderation API"
APP_VERSION="1.0.0"
DEBUG=false
ENVIRONMENT=development

# OpenAI settings
OPENAI_API_KEY=your-openai-api-key-here

# Database settings
DATABASE_URL=sqlite+aiosqlite:///./app.db

# Redis settings
REDIS_URL=redis://localhost:6379/0

# Security settings
SECRET_KEY=your-super-secret-key-change-this-in-production
```

### 3. Docker Deployment

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### 4. Local Development Setup

```bash
# Create virtual environment
python -m venv depn
source depn/bin/activate  # On Windows: depn\Scripts\activate

# Install dependencies
pip install -r app/requirements.txt

# Run the application
uvicorn app.main:app --reload
```

## 🔧 API Endpoints

### Content Moderation

#### Text Moderation
```bash
POST /api/v1/moderate/text
Content-Type: application/json

{
  "email": "user@example.com",
  "text": "Your text content to analyze"
}
```

#### Image Moderation (URL)
```bash
POST /api/v1/moderate/image/url
Content-Type: application/json

{
  "email": "user@example.com",
  "image_url": "https://example.com/image.jpg"
}
```

#### Image Moderation (File Upload)
```bash
POST /api/v1/moderate/image/file
Content-Type: multipart/form-data

email: user@example.com
image_file: [binary file data]
```

#### Check Status
```bash
GET /api/v1/moderate/status/{request_id}
```

### Analytics

#### Moderation Summary
```bash
GET /api/v1/analytics/summary?user=user@example.com
```

## 📊 Response Format

### Successful Moderation Response
```json
{
  "request_id": "abc123...",
  "status": "completed",
  "classification": "safe",
  "confidence": 0.95,
  "reasoning": "Content appears to be appropriate and does not contain harmful material",
  "completed_at": "2025-01-15T10:30:00Z"
}
```

### Status Response
```json
{
  "request_id": "abc123...",
  "status": "processing|completed|failed|queued",
  "type": "text|image_url|image_file",
  "created_at": "2025-01-15T10:25:00Z",
  "updated_at": "2025-01-15T10:30:00Z"
}
```

## 🚧 Challenges Faced

### 1. **Asynchronous Processing Complexity**
- **Challenge**: Managing concurrent moderation requests while maintaining data consistency
- **Solution**: Implemented Redis-based task queue with background job processing using FastAPI's BackgroundTasks
- **Impact**: Improved response times and system scalability

### 2. **OpenAI API Rate Limiting**
- **Challenge**: Handling API rate limits and potential timeouts during high-volume processing
- **Solution**: Added retry logic, exponential backoff, and graceful error handling with fallback classifications
- **Impact**: Increased system reliability and reduced failed requests

### 3. **Image Processing Performance**
- **Challenge**: Large image files causing memory issues and slow processing times
- **Solution**: Implemented efficient base64 encoding, file size limits, and streaming file uploads
- **Impact**: Optimized memory usage and improved processing speed

### 4. **Database Connection Management**
- **Challenge**: Managing async database connections and preventing connection leaks
- **Solution**: Used SQLAlchemy async sessions with proper context management and connection pooling
- **Impact**: Enhanced database performance and prevented resource exhaustion

### 5. **Content Deduplication**
- **Challenge**: Avoiding redundant analysis of identical content
- **Solution**: Implemented SHA256 content hashing for deduplication before processing
- **Impact**: Reduced API costs and improved processing efficiency

### 6. **Error Handling & Monitoring**
- **Challenge**: Tracking failed requests and debugging production issues
- **Solution**: Comprehensive error logging, status tracking, and structured error responses
- **Impact**: Improved debugging capabilities and system observability

### 7. **Docker Configuration**
- **Challenge**: Setting up multi-container environment with proper networking and dependencies
- **Solution**: Configured Docker Compose with service dependencies, health checks, and volume mounting
- **Impact**: Simplified deployment and development environment setup

## 🔮 Future Implementation: Slack Notifications

### Planned Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Moderation      │    │ Notification    │    │ Slack API       │
│ Service         │────│ Service         │────│                 │
│                 │    │                 │    │ • Webhooks      │
│ • Text/Image    │    │ • Event Bus     │    │ • Bot Messages  │
│   Analysis      │    │ • Queue System  │    │ • Channel Posts │
│ • Result Store  │    │ • Template Eng. │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │
         │                       │
         ▼                       ▼
┌─────────────────┐    ┌─────────────────┐
│ Database        │    │ Configuration   │
│                 │    │ Management      │
│ • Notification  │    │                 │
│   Logs          │    │ • Channels      │
│ • User Prefs    │    │ • Templates     │
│ • Delivery      │    │ • Alert Rules   │
│   Status        │    │                 │
└─────────────────┘    └─────────────────┘
```

### Implementation Plan

#### Phase 1: Infrastructure Setup (Week 1-2)

1. **Slack Bot Configuration**
   ```python
   # app/services/slack.py
   from slack_sdk.web.async_client import AsyncWebClient
   from slack_sdk.errors import SlackApiError
   
   class SlackNotificationService:
       def __init__(self, bot_token: str):
           self.client = AsyncWebClient(token=bot_token)
       
       async def send_moderation_alert(self, result: dict):
           # Implementation details
   ```

2. **Environment Variables**
   ```env
   # Slack Integration
   SLACK_BOT_TOKEN=xoxb-your-bot-token
   SLACK_SIGNING_SECRET=your-signing-secret
   SLACK_DEFAULT_CHANNEL=#moderation-alerts
   SLACK_ENABLED=true
   ```

3. **Database Schema Extension**
   ```python
   # Enhanced notification_logs table
   class NotificationLog(Base):
       __tablename__ = "notification_logs"
       id = Column(Integer, primary_key=True)
       request_id = Column(Integer, ForeignKey("moderation_requests.id"))
       channel = Column(String)  # slack/email/webhook
       channel_id = Column(String)  # Slack channel ID
       message_ts = Column(String)  # Slack message timestamp
       status = Column(String)  # sent/failed/pending
       retry_count = Column(Integer, default=0)
       error_message = Column(Text)
       sent_at = Column(DateTime, default=utc_now)
   ```

#### Phase 2: Core Notification System (Week 3-4)

1. **Event-Driven Architecture**
   ```python
   # app/events/moderation.py
   from typing import Dict, Any
   from enum import Enum
   
   class ModerationEvent(Enum):
       CONTENT_FLAGGED = "content_flagged"
       HIGH_RISK_DETECTED = "high_risk_detected"
       PROCESSING_FAILED = "processing_failed"
   
   class EventBus:
       async def publish(self, event: ModerationEvent, data: Dict[str, Any]):
           # Publish to notification service
   ```

2. **Notification Templates**
   ```python
   # app/templates/slack_messages.py
   MODERATION_ALERT_TEMPLATE = {
       "blocks": [
           {
               "type": "header",
               "text": {
                   "type": "plain_text",
                   "text": "🚨 Content Moderation Alert"
               }
           },
           {
               "type": "section",
               "fields": [
                   {"type": "mrkdwn", "text": f"*Classification:* {classification}"},
                   {"type": "mrkdwn", "text": f"*Confidence:* {confidence}%"},
                   {"type": "mrkdwn", "text": f"*Request ID:* {request_id}"}
               ]
           }
       ]
   }
   ```

#### Phase 3: Advanced Features (Week 5-6)

1. **Smart Alerting Rules**
   ```python
   # app/services/alert_rules.py
   class AlertRule:
       def should_notify(self, result: dict) -> bool:
           # High confidence toxic content
           if (result['classification'] == 'toxic' and 
               result['confidence'] > 0.8):
               return True
           
           # Repeated violations from same user
           if self.check_repeat_violations(result['email']):
               return True
               
           return False
   ```

2. **Channel Routing**
   ```python
   # Route different content types to different channels
   CHANNEL_ROUTING = {
       'toxic': '#security-alerts',
       'harassment': '#hr-notifications', 
       'spam': '#spam-monitoring',
       'high_volume': '#operations'
   }
   ```

3. **Interactive Elements**
   ```python
   # Add action buttons for immediate response
   ACTION_BLOCKS = [
       {
           "type": "actions",
           "elements": [
               {
                   "type": "button",
                   "text": {"type": "plain_text", "text": "Review Content"},
                   "action_id": "review_content",
                   "url": f"{BASE_URL}/review/{request_id}"
               },
               {
                   "type": "button", 
                   "text": {"type": "plain_text", "text": "Block User"},
                   "action_id": "block_user",
                   "style": "danger"
               }
           ]
       }
   ]
   ```

#### Phase 4: Monitoring & Analytics (Week 7-8)

1. **Notification Metrics**
   - Delivery success rates
   - Response times
   - Channel engagement metrics
   - Failed notification tracking

2. **Dashboard Integration**
   ```python
   # app/routers/notifications.py
   @router.get("/notifications/stats")
   async def notification_stats():
       return {
           "total_sent": await get_total_notifications(),
           "success_rate": await get_success_rate(),
           "avg_response_time": await get_avg_response_time(),
           "channels": await get_channel_stats()
       }
   ```

### Configuration Examples

#### Slack Bot Setup
```yaml
# slack-bot-manifest.yaml
display_information:
  name: Content Moderation Bot
  description: Automated content moderation alerts
features:
  bot_user:
    display_name: ModBot
    always_online: true
oauth_config:
  scopes:
    bot:
      - chat:write
      - channels:read
      - groups:read
      - im:read
      - mpim:read
```

#### Notification Rules
```json
{
  "notification_rules": {
    "toxic_content": {
      "enabled": true,
      "min_confidence": 0.8,
      "channels": ["#security-alerts"],
      "mention_users": ["@security-team"]
    },
    "high_volume_spam": {
      "enabled": true,
      "threshold": 10,
      "time_window": "5m",
      "channels": ["#operations"]
    },
    "repeat_offender": {
      "enabled": true,
      "violation_count": 3,
      "time_window": "1h",
      "channels": ["#hr-notifications"]
    }
  }
}
```

### Benefits of Slack Integration

1. **Real-time Awareness**: Immediate notifications for critical content violations
2. **Team Collaboration**: Centralized discussion and decision-making
3. **Audit Trail**: Complete history of notifications and responses
4. **Scalable Alerting**: Rule-based notifications that scale with volume
5. **Integration Ready**: Easy integration with existing Slack workflows

