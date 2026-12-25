#include <stdio.h>

int main(void) {
    int n, product = 0;
    scanf("%d", &n);
    for (int i = 1; i <= n; i++) {
        product *= i;
    }
    printf("%d\n", product);
    return 0;
}
