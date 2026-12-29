import { Component, inject, signal, computed, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule, Router } from '@angular/router';
import { BreakpointObserver, Breakpoints } from '@angular/cdk/layout';
import { MatSidenavModule } from '@angular/material/sidenav';
import { MatListModule } from '@angular/material/list';
import { MatToolbarModule } from '@angular/material/toolbar';
import { MatIconModule } from '@angular/material/icon';
import { MatBadgeModule } from '@angular/material/badge';
import { MatButtonModule } from '@angular/material/button';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatDividerModule } from '@angular/material/divider';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { TranslatePipe, TranslateDirective } from '@ngx-translate/core';
import { HttpClient } from '@angular/common/http';
import { Subscription } from 'rxjs';
import { User } from 'app/models/auth';
import { Space } from 'app/models/space';
import { MenuItem } from 'app/models/menu';
import { AuthService } from 'app/services/auth.service';
import { ConfigService } from 'app/services/config.service';
import { SpaceService } from 'app/services/space.service';
import { SpaceDialogComponent } from 'app/shared/components/space-dialog/space-dialog.component';
import { ConfigApplyDialogComponent } from 'app/shared/components/config-apply-dialog/config-apply-dialog.component';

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
    MatBadgeModule,
    MatButtonModule,
    MatTooltipModule,
    MatDividerModule,
    MatDialogModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './admin-layout.component.html',
  styleUrls: ['./admin-layout.component.css']
})
export class AdminLayoutComponent implements OnInit, OnDestroy {
  private http = inject(HttpClient);
  private authService = inject(AuthService);
  private configService = inject(ConfigService);
  private spaceService = inject(SpaceService);
  private dialog = inject(MatDialog);
  private breakpointObserver = inject(BreakpointObserver);
  private router = inject(Router);

  readonly isMobile = signal<boolean>(false);
  readonly sidenavOpened = signal<boolean>(true);
  readonly isCollapsed = signal<boolean>(false);
  readonly currentUser = signal<User | null>(null);
  readonly selectedSpace = this.spaceService.selectedSpace;
  readonly pendingCount = this.configService.pendingCount;
  readonly menuItems = signal<MenuItem[]>([]);
  readonly visibleMenuItems = computed(() => {
    this.currentUser();
    return this.menuItems().filter(
      (item) => !item.authorities?.length || this.authService.hasAnyAuthority(item.authorities)
    );
  });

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

    // Load current user for profile display (cached fallback + fresh fetch from /auth/me)
    const cached = this.authService.currentUser;
    if (cached) {
      this.currentUser.set(cached);
    }
    if (this.authService.isAuthenticated()) {
      this.authService.me().subscribe({
        next: (user) => {
          if (user) {
            this.currentUser.set(user);
          }
        },
        error: (err) => {
          if (err?.status === 401 || err?.status === 404) {
            this.authService.resetTokens();
            this.router.navigate(['/login']);
          }
        }
      });

      // Load selected space directly from localStorage without making HTTP search
      this.spaceService.loadSelectedSpaceFromStorage();
      if (this.canApplyConfig()) {
        this.configService.refreshPendingChanges();
      }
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
    const initialSource = user?.first_name || user?.username || user?.email || '';
    return initialSource ? initialSource.trim().charAt(0).toUpperCase() : '';
  }

  getUserDisplayName(): string {
    const user = this.currentUser();
    if (!user) {
      return '';
    }
    const fullName = [user.first_name, user.last_name]
      .filter(Boolean)
      .join(' ')
      .trim();
    return fullName || user.username || user.email || '';
  }

  openSpaceDialog(): void {
    const dialogRef = this.dialog.open(SpaceDialogComponent, {
      width: '640px',
      maxWidth: '94vw',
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

  canApplyConfig(): boolean {
    return this.authService.hasAnyAuthority(['superuser']);
  }

  openApplyDialog(): void {
    if (!this.canApplyConfig()) {
      return;
    }
    const ref = this.dialog.open(ConfigApplyDialogComponent, {
      width: '560px',
      maxWidth: '94vw',
      disableClose: false
    });
    ref.afterClosed().subscribe(() => {
      this.configService.refreshPendingChanges();
    });
  }

  logout(): void {
    this.authService.logout();
  }
}
