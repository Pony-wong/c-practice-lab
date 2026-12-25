#include <stdio.h>

int *top(int *a, int n) {
    int *best = a;
    for (int i = 1; i < n; i++) {
        if (a[i] >= *best) {
            best = &a[i];
        }
    }
    return best;
}

int main(void) {
    int n;
    scanf("%d", &n);
    int a[n];
    for (int i = 0; i < n; i++) {
        scanf("%d", &a[i]);
    }
    *top(a, n) = 0;
    for (int i = 0; i < n; i++) {
        printf("%d ", a[i]);
    }
    printf("\n");
    return 0;
}
