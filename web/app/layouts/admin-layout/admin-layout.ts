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
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { TranslatePipe, TranslateDirective } from '@ngx-translate/core';
import { HttpClient } from '@angular/common/http';
import { Subscription } from 'rxjs';
import { User } from '../../models/oauth';
import { Space } from '../../models/space';
import { MenuItem } from '../../models/menu';
import { OAuthService } from '../../services/oauth.service';
import { SpaceService } from '../../services/space.service';
import { SpaceDialogComponent } from '../../components/space-dialog/space-dialog.component';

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
    MatDialogModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './admin-layout.html',
  styleUrls: ['./admin-layout.css']
})
export class AdminLayoutComponent implements OnInit, OnDestroy {
  private http = inject(HttpClient);
  private oauthService = inject(OAuthService);
  private spaceService = inject(SpaceService);
  private dialog = inject(MatDialog);
  private breakpointObserver = inject(BreakpointObserver);
  private router = inject(Router);

  readonly isMobile = signal<boolean>(false);
  readonly sidenavOpened = signal<boolean>(true);
  readonly isCollapsed = signal<boolean>(false);
  readonly currentUser = signal<User | null>(null);
  readonly selectedSpace = this.spaceService.selectedSpace;
  readonly menuItems = signal<MenuItem[]>([]);

  private bpSubscription?: Subscription;

  ngOnInit(): void {
    // Load navigation items from assets/menu.json
    this.http.get<MenuItem[]>('./assets/menu.json').subscribe({
      next: (items) => this.menuItems.set(items || []),
      error: (err) => console.error('Failed to load menu items', err)
    });

    // Load persisted collapse preference on desktop
    const savedCollapsed = localStorage.getItem('linkon_sidebar_collapsed');
    if (savedCollapsed !== null) {
      this.isCollapsed.set(savedCollapsed === 'true');
    }

    // Load current user for profile display (cached fallback + fresh fetch from /userinfo)
    const cached = this.oauthService.currentUser;
    if (cached) {
      this.currentUser.set(cached);
    }
    if (this.oauthService.isAuthenticated()) {
      this.oauthService.userInfo().subscribe({
        next: (user) => {
          if (user) {
            this.currentUser.set(user);
          }
        },
        error: () => {}
      });

      // Load selected space directly from localStorage without making HTTP search
      this.spaceService.loadSelectedSpaceFromStorage();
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
    const initialSource = user?.given_name || user?.firstName || user?.name || user?.preferred_username || user?.username || '';
    return initialSource ? initialSource.trim().charAt(0).toUpperCase() : '';
  }

  getUserDisplayName(): string {
    const user = this.currentUser();
    if (!user) {
      return '';
    }
    const fullName = [user.given_name || user.firstName, user.family_name || user.lastName]
      .filter(Boolean)
      .join(' ')
      .trim();
    return fullName || user.name || user.preferred_username || user.username || user.email || '';
  }

  openSpaceDialog(): void {
    const dialogRef = this.dialog.open(SpaceDialogComponent, {
      width: '460px',
      maxWidth: '92vw',
      data: {
        selectedSpace: this.selectedSpace()
      }
    });

    dialogRef.afterClosed().subscribe((result: Space | undefined) => {
      if (result) {
        this.spaceService.setSelectedSpace(result);
      }
    });
  }

  getSpaceInitial(): string {
    const space = this.selectedSpace();
    return (space?.name || 'S').trim().charAt(0).toUpperCase();
  }

  logout(): void {
    this.oauthService.logout();
  }
}
