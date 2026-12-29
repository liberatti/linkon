import { Routes } from '@angular/router';
import { AdminLayoutComponent } from './layouts/admin-layout/admin-layout.component';
import { authGuard, superuserGuard } from './guards/auth.guard';

export const routes: Routes = [
  {
    path: 'login',
    loadComponent: () =>
      import('./features/auth/login/login.component').then(m => m.LoginComponent),
  },
  {
    path: 'register',
    loadComponent: () =>
      import('./features/auth/register/register.component').then(m => m.RegisterComponent),
  },
  {
    path: '',
    component: AdminLayoutComponent,
    canActivate: [authGuard],
    children: [
      {
        path: 'dashboard',
        loadComponent: () =>
          import('./features/dashboard/dashboard.component').then(m => m.DashboardComponent),
      },
      {
        path: 'peers',
        loadComponent: () =>
          import('./features/peers/peers.component').then(m => m.PeersComponent),
      },
      {
        path: 'rules',
        loadComponent: () =>
          import('./features/rules/rules.component').then(m => m.RulesComponent),
      },
      {
        path: 'config',
        canActivate: [superuserGuard],
        loadComponent: () =>
          import('./features/config/config.component').then(m => m.ConfigComponent),
      },
      {
        path: 'users',
        canActivate: [superuserGuard],
        loadComponent: () =>
          import('./features/users/users.component').then(m => m.UsersComponent),
      },
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
    ],
  },
  {
    path: '**',
    redirectTo: 'dashboard',
  },
];
