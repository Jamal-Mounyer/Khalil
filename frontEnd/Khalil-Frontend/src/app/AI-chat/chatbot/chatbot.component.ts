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
  activeSessionId: string = '';
  newMessage: string = '';
  showHistoryMobile: boolean = false;
  isTyping: boolean = false;

  constructor(private chatbotService: ChatbotService) {}

  ngOnInit() {
    this.createNewChat();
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
    const newId = Date.now().toString();
    const newSession: ChatSession = {
      id: newId,
      title: 'New Chat',
      time: new Date(),
      messages: [
        {
          sender: 'ai',
          content: 'Hello! I am Khalil AI. How can I help you today?',
          time: new Date()
        }
      ]
    };
    this.sessions.unshift(newSession);
    this.activeSessionId = newId;
    this.showHistoryMobile = false;
    this.scrollToBottom();
  }

  selectSession(sessionId: string) {
    this.activeSessionId = sessionId;
    this.showHistoryMobile = false;
    this.scrollToBottom();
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

    this.chatbotService.sendMessage(userMessage, session.id).subscribe({
      next: (response) => {
        session.messages.push({
          sender: 'ai',
          content: response.content || response.message || 'I am sorry, I received an incomplete response.',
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
