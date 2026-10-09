import { Component, inject, signal, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule, Router } from '@angular/router';
import { BreakpointObserver, Breakpoints } from '@angular/cdk/layout';
import { MatSidenavModule } from '@angular/material/sidenav';
import { MatListModule } from '@angular/material/list';
import { MatToolbarModule } from '@angular/material/toolbar';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatDividerModule } from '@angular/material/divider';
import { TranslatePipe, TranslateDirective } from '@ngx-translate/core';
import { Subscription } from 'rxjs';
import { OAuthService } from '../../services/oauth.service';

@Component({
  selector: 'app-admin-layout',
  standalone: true,
  imports: [
    CommonModule, 
    RouterModule, 
    MatSidenavModule,
    MatListModule,
    MatToolbarModule, 
    MatIconModule,
    MatButtonModule,
    MatTooltipModule,
    MatDividerModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './admin-layout.html',
  styleUrls: ['./admin-layout.css']
})
export class AdminLayoutComponent implements OnInit, OnDestroy {
  private oauthService = inject(OAuthService);
  private breakpointObserver = inject(BreakpointObserver);
  private router = inject(Router);

  readonly isMobile = signal<boolean>(false);
  readonly sidenavOpened = signal<boolean>(true);
  readonly isCollapsed = signal<boolean>(false);
  readonly currentUser = signal<any>(null);

  private bpSubscription?: Subscription;

  ngOnInit(): void {
    // Load persisted collapse preference on desktop
    const savedCollapsed = localStorage.getItem('linkon_sidebar_collapsed');
    if (savedCollapsed !== null) {
      this.isCollapsed.set(savedCollapsed === 'true');
    }

    // Load current user for profile display
    try {
      const u = this.oauthService.userInfo();
      if (u) {
        this.currentUser.set(u);
      }
    } catch {
      // Ignored if unauthenticated or error
    }

    // Responsive breakpoint at 960px (mobile + tablets)
    this.bpSubscription = this.breakpointObserver
      .observe(['(max-width: 960px)'])
      .subscribe(result => {
        const mobile = result.matches;
        this.isMobile.set(mobile);
        if (mobile) {
          this.sidenavOpened.set(false);
        } else {
          this.sidenavOpened.set(true);
        }
      });
  }

  ngOnDestroy(): void {
    this.bpSubscription?.unsubscribe();
  }

  toggleSidebar(): void {
    this.sidenavOpened.update(val => !val);
  }

  toggleCollapse(): void {
    this.isCollapsed.update(val => {
      const next = !val;
      if (!this.isMobile()) {
        localStorage.setItem('linkon_sidebar_collapsed', String(next));
      }
      return next;
    });
  }

  onNavClick(): void {
    if (this.isMobile()) {
      this.sidenavOpened.set(false);
    }
  }

  getUserInitial(): string {
    const user = this.currentUser();
    if (user?.name) return user.name.charAt(0).toUpperCase();
    if (user?.preferred_username) return user.preferred_username.charAt(0).toUpperCase();
    if (user?.email) return user.email.charAt(0).toUpperCase();
    return 'L';
  }

  getUserDisplayName(): string {
    const user = this.currentUser();
    return user?.name || user?.preferred_username || user?.email || 'Administrador';
  }

  logout(): void {
    this.oauthService.logout();
  }
}
