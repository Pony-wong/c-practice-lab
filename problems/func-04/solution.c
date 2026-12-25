#include <stdio.h>

int fold(int n) {
    if (n <= 1) return 0;
    return 1 + fold(n / 2);
}

int main(void) {
    int n;
    scanf("%d", &n);
    printf("%d\n", fold(n));
    return 0;
}
