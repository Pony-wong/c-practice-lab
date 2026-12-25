#include <stdio.h>

int fold(int n) {
    return 1 + fold(n / 2);
}

int main(void) {
    int n;
    scanf("%d", &n);
    printf("%d\n", fold(n));
    return 0;
}
