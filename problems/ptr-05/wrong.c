#include <stdio.h>

int count_pass(const int *begin, const int *end) {
    int count = 0;
    for (const int *p = begin; p <= end; p++) {
        if (*p >= 60) {
            count++;
        }
    }
    return count;
}

int main(void) {
    int n;
    scanf("%d", &n);
    int a[n];
    for (int i = 0; i < n; i++) {
        scanf("%d", &a[i]);
    }
    printf("%d\n", count_pass(a, a + n));
    return 0;
}
