#include <stdio.h>

void check(int x, int *count) {
    if (x % 2 == 0) {
        (*count)++;
    }
}

int main(void) {
    int n, x, count = 0;
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        scanf("%d", &x);
        check(x, &count);
    }
    printf("%d\n", count);
    return 0;
}
