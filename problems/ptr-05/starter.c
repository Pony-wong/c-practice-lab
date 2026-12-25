#include <stdio.h>

int count_pass(const int *begin, const int *end) {
    // 在这里写
    return 0;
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
