import { Injectable, Renderer2, RendererFactory2 } from '@angular/core';

@Injectable({
  providedIn: 'root'
})
export class ThemeService {
  private renderer: Renderer2;

  constructor(rendererFactory: RendererFactory2) {
    this.renderer = rendererFactory.createRenderer(null, null);
    const savedTheme = localStorage.getItem('user-theme') as 'white theme' | 'black theme';
    if (savedTheme) {
      this.setTheme(savedTheme);
    }
  }

  setTheme(theme: 'white theme' | 'black theme') {
    localStorage.setItem('user-theme', theme);
    if (theme === 'black theme') {
      this.renderer.addClass(document.body, 'dark-theme');
      this.renderer.setAttribute(document.documentElement, 'data-theme', 'dark');
    } else {
      this.renderer.removeClass(document.body, 'dark-theme');
      this.renderer.setAttribute(document.documentElement, 'data-theme', 'light');
    }
  }
}
