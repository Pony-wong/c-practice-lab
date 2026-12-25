#include <stdio.h>
#include <string.h>

int main(void) {
    int n;
    char name[21], first[21], last[21];
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        scanf("%20s", name);
        if (i == 0 || strcmp(name, first) > 0) {
            strcpy(first, name);
        }
        if (i == 0 || strcmp(name, last) > 0) {
            strcpy(last, name);
        }
    }
    printf("%s %s\n", first, last);
    return 0;
}
