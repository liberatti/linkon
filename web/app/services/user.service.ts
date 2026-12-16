import { Injectable, Injector } from '@angular/core';
import { APIService } from './api.service';
import { User } from 'app/models/auth';

@Injectable({
  providedIn: 'root'
})
export class UserService extends APIService<User, string> {
  constructor(protected override injector: Injector) {
    super(injector, 'user');
  }
}
