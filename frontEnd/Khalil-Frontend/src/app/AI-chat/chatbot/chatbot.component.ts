import { Component, EventEmitter, Output, ViewChild, ElementRef, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { ChatbotHistoryComponent, ChatSession } from '../chatbot-history/chatbot-history.component';
import { ChatbotService } from '../../services/chatbot.service';
import { AuthService } from '../../services/auth.service';
import { ToastNotificationComponent } from '../../shared/toast-notification/toast-notification.component';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { AiInputBarComponent } from './ai-input-bar/ai-input-bar.component';
import { AiMessageBubbleComponent } from './ai-message-bubble/ai-message-bubble.component';

interface Message {
  sender: 'user' | 'ai';
  content: string;
  time: Date;
}

@Component({
  selector: 'app-chatbot',
  standalone: true,
  imports: [
    CommonModule, 
    FormsModule, 
    ChatbotHistoryComponent, 
    ToastNotificationComponent, 
    TranslocoModule,
    AiInputBarComponent,
    AiMessageBubbleComponent
  ],
  templateUrl: './chatbot.component.html',
  styleUrl: './chatbot.component.css'
})
export class ChatbotComponent implements OnInit {
  @Output() closeChat = new EventEmitter<void>();
  @ViewChild('chatBody') chatBody!: ElementRef;

  sessions: ChatSession[] = [];
  activeSessionId: number | null = null;
  newMessage: string = '';
  showHistoryMobile: boolean = false;
  isTyping: boolean = false;
  selectedMessageIndex: number | null = null;
  showToast: boolean = false;
  toastMessage: string = '';
  currentUser: any = null;

  constructor(
    private chatbotService: ChatbotService,
    private authService: AuthService,
    private http: HttpClient,
    private translocoService: TranslocoService
  ) { }

  ngOnInit() {
    this.authService.getProfile().subscribe(user => {
      this.currentUser = user;
    });
    this.loadSessions();
  }

  loadSessions() {
    this.chatbotService.getSessions().subscribe({
      next: (data) => {
        this.sessions = data.map(s => ({
          id: s.id,
          title: `Chat #${s.id}`,
          time: new Date(s.created_at),
          messages: []
        }));

        if (this.sessions.length > 0) {
          this.selectSession(this.sessions[0].id);
        } else {
          this.createNewChat();
        }
      },
      error: (err) => console.error('Error loading AI sessions:', err)
    });
  }

  get activeSession(): ChatSession | undefined {
    return this.sessions.find(s => s.id === this.activeSessionId);
  }

  get messages(): Message[] {
    return this.activeSession?.messages || [];
  }

  toggleHistory() {
    this.showHistoryMobile = !this.showHistoryMobile;
  }

  createNewChat() {
    this.chatbotService.createSession().subscribe({
      next: (session) => {
        const newSession: ChatSession = {
          id: session.id,
          title: `Chat #${session.id}`,
          time: new Date(session.created_at),
          messages: [
            {
              sender: 'ai',
              content: this.translocoService.translate('aiChat.welcomeMessage') || 'Hello! I am Khalil AI. How can I help you today?',
              time: new Date()
            }
          ]
        };
        this.sessions.unshift(newSession);
        this.activeSessionId = session.id;
        this.showHistoryMobile = false;
        this.scrollToBottom();
      },
      error: (err) => console.error('Error creating new session:', err)
    });
  }

  selectSession(sessionId: number) {
    this.activeSessionId = sessionId;
    const session = this.activeSession;
    if (session && session.messages.length <= 1) { // Only fetch if not already loaded (except welcome msg)
      this.loadHistory(sessionId);
    }
    this.showHistoryMobile = false;
    this.scrollToBottom();
  }

  private loadHistory(sessionId: number) {
    this.chatbotService.getHistory(sessionId).subscribe({
      next: (prompts) => {
        const mappedMessages: Message[] = [];
        mappedMessages.push({
          sender: 'ai',
          content: this.translocoService.translate('aiChat.welcomeMessage') || 'Hello! I am Khalil AI. How can I help you today?',
          time: new Date()
        });

        prompts.reverse().forEach(p => {
          mappedMessages.push({
            sender: 'user',
            content: p.content,
            time: new Date(p.created_at)
          });
          if (p.response_message) {
            mappedMessages.push({
              sender: 'ai',
              content: p.response_message,
              time: new Date(p.created_at)
            });
          }
        });

        if (this.activeSession) {
          this.activeSession.messages = mappedMessages;
          this.scrollToBottom();
        }
      },
      error: (err) => console.error('Error loading history:', err)
    });
  }

  sendMessage() {
    if (!this.newMessage.trim() || !this.activeSession || this.isTyping) return;

    const session = this.activeSession;
    const userMessage = this.newMessage.trim();

    if (session.messages.filter(m => m.sender === 'user').length === 0) {
      session.title = userMessage.length > 30
        ? userMessage.substring(0, 30) + '...'
        : userMessage;
    }

    session.messages.push({
      sender: 'user',
      content: userMessage,
      time: new Date()
    });

    this.newMessage = '';
    this.isTyping = true;
    this.scrollToBottom();

    this.chatbotService.sendPrompt(Number(session.id), userMessage).subscribe({
      next: (response) => {
        const aiResponse = response.answer;

        session.messages.push({
          sender: 'ai',
          content: aiResponse,
          time: new Date()
        });
        this.isTyping = false;
        this.scrollToBottom();
      },
      error: (err) => {
        console.error('AI Chat Error:', err);
        session.messages.push({
          sender: 'ai',
          content: this.translocoService.translate('aiChat.errorMessage') || 'Sorry, I am having trouble connecting to the backend right now. Please try again later.',
          time: new Date()
        });
        this.isTyping = false;
        this.scrollToBottom();
      }
    });
  }

  scrollToBottom() {
    setTimeout(() => {
      if (this.chatBody) {
        const element = this.chatBody.nativeElement;
        element.scrollTop = element.scrollHeight;
      }
    }, 100);
  }

  onClose() {
    this.closeChat.emit();
  }

  toggleReportButton(index: number, msg: Message): void {
    if (msg.sender === 'ai') {
      this.selectedMessageIndex = this.selectedMessageIndex === index ? null : index;
    }
  }

  reportMessage(index: number, msg: Message, event: Event): void {
    event.stopPropagation();
    
    let promptMsg = 'Unknown prompt';
    for (let i = index - 1; i >= 0; i--) {
      if (this.messages[i].sender === 'user') {
        promptMsg = this.messages[i].content;
        break;
      }
    }

    const username = this.currentUser?.username || 'Unknown User';
    const reportData = {
      type: 'AI chatbot',
      title: `reported meassage from(${username})`,
      content: `Prompt: ${promptMsg}\nanswer: ${msg.content}`
    };

    const token = localStorage.getItem('access_token');
    const headers = new HttpHeaders({ 'Authorization': `Bearer ${token}` });

    this.http.post('http://127.0.0.1:8000/api/report/', reportData, { headers }).subscribe({
      next: () => {
        this.toastMessage = this.translocoService.translate('aiChat.reportSuccess') || 'reported successfully';
        this.showToast = true;
        this.selectedMessageIndex = null;
        setTimeout(() => this.showToast = false, 3000);
      },
      error: (err) => {
        console.error('Error reporting AI message:', err);
      }
    });
  }
}
