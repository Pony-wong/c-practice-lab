#include <stdio.h>

int is_prime(int n) {
    for (int i = 2; i < n; i++) {
        if (n % i == 0) {
            return 0;
        } else {
            return 1;
        }
    }
    return 1;
}

int main(void) {
    int n;
    scanf("%d", &n);
    if (is_prime(n)) {
        printf("yes\n");
    } else {
        printf("no\n");
    }
    return 0;
}
