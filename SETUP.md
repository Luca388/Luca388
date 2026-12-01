# 적용 방법

대상 저장소: https://github.com/Luca388/Luca388

1. README.md를 저장소 루트에 덮어씁니다.
2. scripts/update_readme.py와 .github/workflows/update-profile.yml을 같은 경로에 추가합니다.
3. main 브랜치에 커밋하면 기여 목록 갱신이 실행됩니다.
4. Actions에서 Update profile contributions의 실행 결과를 확인합니다.

이후 매일 한국 시간 오전 9시경 외부 공개 저장소의 병합된 PR 8개를 최근 업데이트 순서로 갱신합니다. 예약 실행은 지연될 수 있습니다.
추가 API 키나 유료 서비스는 필요 없습니다. 프로젝트 설명과 블로그 링크는 고정입니다.
장기간 저장소 활동이 없으면 GitHub가 예약 실행을 중단할 수 있으며 Actions에서 다시 활성화할 수 있습니다.

실행 시 git push 권한 오류가 나면 Settings → Actions → General → Workflow permissions에서 Read and write permissions를 허용하세요.
