import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { REST_API_URL } from 'app/app.tokens';
import { AccessRule, AccessRuleCreateRequest } from 'app/models/rule';

@Injectable({
  providedIn: 'root'
})
export class RuleService {
  private http = inject(HttpClient);
  private baseUrl = inject(REST_API_URL);

  listBySpace(spaceId: number): Observable<AccessRule[]> {
    return this.http.get<AccessRule[]>(`${this.baseUrl}/api/space/${spaceId}/rules`);
  }

  createRule(spaceId: number, payload: AccessRuleCreateRequest): Observable<AccessRule> {
    return this.http.post<AccessRule>(`${this.baseUrl}/api/space/${spaceId}/rules`, payload);
  }

  updateRule(spaceId: number, ruleId: string, payload: AccessRuleCreateRequest): Observable<AccessRule> {
    return this.http.put<AccessRule>(`${this.baseUrl}/api/space/${spaceId}/rules/${ruleId}`, payload);
  }

  toggleRuleStatus(spaceId: number, ruleId: string, isActive: boolean): Observable<AccessRule> {
    return this.http.patch<AccessRule>(
      `${this.baseUrl}/api/space/${spaceId}/rules/${ruleId}/status`,
      { is_active: isActive }
    );
  }

  deleteRule(spaceId: number, ruleId: string): Observable<any> {
    return this.http.delete(`${this.baseUrl}/api/space/${spaceId}/rules/${ruleId}`);
  }
}
