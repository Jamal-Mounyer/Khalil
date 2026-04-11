import { Component, EventEmitter, Output, ViewChild, ElementRef, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChatbotHistoryComponent, ChatSession } from '../chatbot-history/chatbot-history.component';
import { ChatbotService } from '../../services/chatbot.service';

interface Message {
  sender: 'user' | 'ai';
  content: string;
  time: Date;
}

@Component({
  selector: 'app-chatbot',
  standalone: true,
  imports: [CommonModule, FormsModule, ChatbotHistoryComponent],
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

  constructor(private chatbotService: ChatbotService) { }

  ngOnInit() {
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
              content: 'Hello! I am Khalil AI. How can I help you today?',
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
          content: 'Hello! I am Khalil AI. How can I help you today?',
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
        const aiResponse = response.json?.prompt || response.response_message || 'I am sorry, I received an incomplete response.';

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
          content: 'Sorry, I am having trouble connecting to the backend right now. Please try again later.',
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
}
