#include <stdio.h>

int main(void) {
    int n;
    char s[21];
    FILE *f = fopen("list.txt", "w");
    if (f == NULL) {
        return 0;
    }
    scanf("%d", &n);
    for (int i = 1; i <= n; i++) {
        scanf("%20s", s);
        fprintf(f, "%d. %s\n", i, s);
    }
    fclose(f);
    return 0;
}
